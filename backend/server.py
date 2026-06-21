from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

import os
import csv
import io
import uuid
import logging
from datetime import datetime, timezone, timedelta

from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, UploadFile, File, Response
from fastapi.responses import RedirectResponse
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List

import auth as authmod
import llm
import emailer
import sample_data as sd

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("burokratix")

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

app = FastAPI(title="Bürokratix Marketing")
api = APIRouter(prefix="/api")

LANGS = {"EN": "English", "TR": "Turkish", "AR": "Arabic", "UK": "Ukrainian", "RU": "Russian", "DE": "German"}


# ---------- helpers ----------
def now_iso():
    return datetime.now(timezone.utc).isoformat()


def nid():
    return str(uuid.uuid4())


async def require_user(request: Request) -> dict:
    token = authmod.get_token_from_request(request)
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = authmod.decode_token(token)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user = await db.users.find_one({"email": payload.get("email")}, {"_id": 0, "password_hash": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except authmod.jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except authmod.jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


def tracking_pixel(base: str, send_id: str) -> str:
    return f'<img src="{base}api/email/track/open/{send_id}" width="1" height="1" style="display:none" alt=""/>'


# ---------- models ----------
class LoginIn(BaseModel):
    email: EmailStr
    password: str


class WaitlistIn(BaseModel):
    email: EmailStr
    locale: Optional[str] = "EN"


class TemplateUpdate(BaseModel):
    name: Optional[str] = None
    subject: Optional[str] = None
    title: Optional[str] = None
    body: Optional[str] = None
    cta_text: Optional[str] = None
    cta_url: Optional[str] = None


class VideoScriptIn(BaseModel):
    topic: str
    language: str = "EN"
    duration: int = 20


class SocialCalendarIn(BaseModel):
    include_turkish: bool = True
    focus: Optional[str] = None


class HouseSettings(BaseModel):
    email: EmailStr
    min_deal_score: int = 65
    max_price: int = 1500
    districts: List[str] = []


# ---------- auth ----------
@api.post("/auth/login")
async def login(body: LoginIn, response: Response):
    email = body.email.lower()
    user = await db.users.find_one({"email": email})
    if not user or not authmod.verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = authmod.create_access_token(str(user["_id"]), email)
    response.set_cookie("access_token", token, httponly=True, samesite="lax", max_age=604800, path="/")
    return {"token": token, "user": {"email": user["email"], "name": user.get("name"), "role": user.get("role")}}


@api.get("/auth/me")
async def me(user: dict = Depends(require_user)):
    return user


@api.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie("access_token", path="/")
    return {"ok": True}


# ---------- waitlist ----------
async def enroll_drip(subscriber_email: str, base: str):
    templates = {t["key"]: t for t in await db.templates.find({}, {"_id": 0}).to_list(50)}
    now = datetime.now(timezone.utc)
    schedule = [("welcome", 0), ("feature", 3), ("launch", 7)]
    for key, day in schedule:
        tpl = templates.get(key)
        if not tpl:
            continue
        send_id = nid()
        send_at = now + timedelta(days=day)
        record = {
            "id": send_id,
            "type": "drip",
            "template_key": key,
            "campaign": f"Drip · {tpl['name']}",
            "recipient": subscriber_email,
            "subject": tpl["subject"],
            "status": "scheduled",
            "opened": False,
            "clicked": False,
            "open_count": 0,
            "click_count": 0,
            "scheduled_for": send_at.isoformat(),
            "sent_at": None,
            "created_at": now_iso(),
        }
        await db.email_sends.insert_one(record)
        if day == 0:
            await deliver_send(send_id, base)


async def deliver_send(send_id: str, base: str):
    rec = await db.email_sends.find_one({"id": send_id}, {"_id": 0})
    if not rec or rec["status"] == "sent":
        return
    tpl = await db.templates.find_one({"key": rec["template_key"]}, {"_id": 0})
    if not tpl:
        return
    body = tpl["body"]
    cta_url = f"{base}api/email/track/click/{send_id}"
    html = sd.brand_email_wrapper(tpl["title"], body + tracking_pixel(base, send_id), tpl.get("cta_text", ""), cta_url)
    result = await emailer.send_email(rec["recipient"], tpl["subject"], html)
    await db.email_sends.update_one({"id": send_id}, {"$set": {
        "status": "sent" if result["status"] in ("sent", "simulated") else "failed",
        "simulated": result.get("simulated", True),
        "sent_at": now_iso(),
    }})


@api.post("/v1/waitlist")
async def waitlist_signup(body: WaitlistIn, request: Request):
    email = body.email.lower()
    base = str(request.base_url)
    existing = await db.waitlist.find_one({"email": email})
    if existing:
        return {"ok": True, "message": "Already on the waitlist"}
    await db.waitlist.insert_one({
        "id": nid(), "email": email, "locale": (body.locale or "EN").upper(),
        "created_at": now_iso(),
    })
    await enroll_drip(email, base)
    return {"ok": True, "message": "Welcome to the Bürokratix waitlist"}


@api.get("/waitlist")
async def list_waitlist(user: dict = Depends(require_user)):
    items = await db.waitlist.find({}, {"_id": 0}).sort("created_at", -1).to_list(2000)
    return {"count": len(items), "items": items}


@api.get("/waitlist/timeseries")
async def waitlist_timeseries(user: dict = Depends(require_user)):
    items = await db.waitlist.find({}, {"_id": 0, "created_at": 1}).to_list(5000)
    buckets = {}
    for it in items:
        day = (it.get("created_at") or "")[:10]
        if day:
            buckets[day] = buckets.get(day, 0) + 1
    series = [{"date": d, "signups": c} for d, c in sorted(buckets.items())]
    return {"series": series, "total": len(items)}


# ---------- templates / email ----------
async def seed_templates():
    for t in sd.DEFAULT_TEMPLATES:
        exists = await db.templates.find_one({"key": t["key"]})
        if not exists:
            await db.templates.insert_one({**t, "id": nid(), "updated_at": now_iso()})


@api.get("/templates")
async def get_templates(user: dict = Depends(require_user)):
    items = await db.templates.find({}, {"_id": 0}).sort("day", 1).to_list(50)
    return {"items": items}


@api.put("/templates/{tid}")
async def update_template(tid: str, body: TemplateUpdate, user: dict = Depends(require_user)):
    update = {k: v for k, v in body.model_dump().items() if v is not None}
    update["updated_at"] = now_iso()
    res = await db.templates.update_one({"id": tid}, {"$set": update})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Template not found")
    tpl = await db.templates.find_one({"id": tid}, {"_id": 0})
    return tpl


@api.post("/templates/{tid}/test")
async def test_template(tid: str, request: Request, user: dict = Depends(require_user)):
    tpl = await db.templates.find_one({"id": tid}, {"_id": 0})
    if not tpl:
        raise HTTPException(status_code=404, detail="Template not found")
    base = str(request.base_url)
    send_id = nid()
    await db.email_sends.insert_one({
        "id": send_id, "type": "test", "template_key": tpl["key"], "campaign": "Test send",
        "recipient": user["email"], "subject": tpl["subject"], "status": "scheduled",
        "opened": False, "clicked": False, "open_count": 0, "click_count": 0,
        "scheduled_for": now_iso(), "sent_at": None, "created_at": now_iso(),
    })
    await deliver_send(send_id, base)
    return {"ok": True, "sent_to": user["email"], "simulated": not emailer.email_enabled()}


@api.post("/campaigns/broadcast/{tid}")
async def broadcast(tid: str, request: Request, user: dict = Depends(require_user)):
    tpl = await db.templates.find_one({"id": tid}, {"_id": 0})
    if not tpl:
        raise HTTPException(status_code=404, detail="Template not found")
    base = str(request.base_url)
    subs = await db.waitlist.find({}, {"_id": 0, "email": 1}).to_list(5000)
    count = 0
    for s in subs:
        send_id = nid()
        await db.email_sends.insert_one({
            "id": send_id, "type": "campaign", "template_key": tpl["key"],
            "campaign": f"Broadcast · {tpl['name']}", "recipient": s["email"], "subject": tpl["subject"],
            "status": "scheduled", "opened": False, "clicked": False, "open_count": 0, "click_count": 0,
            "scheduled_for": now_iso(), "sent_at": None, "created_at": now_iso(),
        })
        await deliver_send(send_id, base)
        count += 1
    return {"ok": True, "recipients": count, "simulated": not emailer.email_enabled()}


@api.post("/email/process-drip")
async def process_drip(request: Request, user: dict = Depends(require_user)):
    base = str(request.base_url)
    now = datetime.now(timezone.utc).isoformat()
    due = await db.email_sends.find({"status": "scheduled", "scheduled_for": {"$lte": now}}, {"_id": 0, "id": 1}).to_list(2000)
    for d in due:
        await deliver_send(d["id"], base)
    return {"ok": True, "processed": len(due)}


@api.get("/email/track/open/{send_id}")
async def track_open(send_id: str):
    await db.email_sends.update_one({"id": send_id}, {"$set": {"opened": True}, "$inc": {"open_count": 1}})
    pixel = bytes.fromhex("47494638396101000100800000000000ffffff21f90401000000002c00000000010001000002024401003b")
    return Response(content=pixel, media_type="image/gif")


@api.get("/email/track/click/{send_id}")
async def track_click(send_id: str):
    await db.email_sends.update_one({"id": send_id}, {"$set": {"opened": True, "clicked": True}, "$inc": {"click_count": 1}})
    return RedirectResponse(url="https://burokratix.app")


@api.get("/email/sends")
async def email_sends(user: dict = Depends(require_user)):
    items = await db.email_sends.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return {"items": items}


@api.get("/email/stats")
async def email_stats(user: dict = Depends(require_user)):
    items = await db.email_sends.find({}, {"_id": 0}).to_list(5000)
    sent = [i for i in items if i["status"] == "sent"]
    opened = [i for i in sent if i.get("opened")]
    clicked = [i for i in sent if i.get("clicked")]
    scheduled = [i for i in items if i["status"] == "scheduled"]
    # per-campaign breakdown
    camps = {}
    for i in sent:
        c = i["campaign"]
        camps.setdefault(c, {"campaign": c, "sent": 0, "opened": 0, "clicked": 0})
        camps[c]["sent"] += 1
        if i.get("opened"):
            camps[c]["opened"] += 1
        if i.get("clicked"):
            camps[c]["clicked"] += 1
    return {
        "total_sent": len(sent),
        "total_opened": len(opened),
        "total_clicked": len(clicked),
        "scheduled": len(scheduled),
        "open_rate": round(len(opened) / len(sent) * 100, 1) if sent else 0,
        "click_rate": round(len(clicked) / len(sent) * 100, 1) if sent else 0,
        "campaigns": list(camps.values()),
        "email_provider_live": emailer.email_enabled(),
    }


# ---------- video ----------
@api.post("/video/script")
async def video_script(body: VideoScriptIn, user: dict = Depends(require_user)):
    lang = LANGS.get(body.language.upper(), "English")
    system = (
        "You are a senior short-form video copywriter for Bürokratix, an app that helps immigrants in Germany "
        "navigate bureaucracy (Anmeldung, Krankenkasse, Steuer-ID, Visa). Tone: calm, reassuring, editorial, modern. "
        "Always return strict JSON only."
    )
    prompt = f"""Create a {body.duration}-second vertical (9:16) video ad script in {lang} about the topic: "{body.topic}".
Return JSON with this exact shape:
{{
  "headline": "short white serif headline (max 6 words, in {lang})",
  "hook": "first 3 seconds spoken line",
  "scenes": [
    {{"timecode": "0-5s", "voiceover": "...", "caption_overlay": "...", "b_roll_prompt": "visual description for stock/AI b-roll"}}
  ],
  "cta": "closing call to action line",
  "caption_text": "full social caption with line breaks",
  "hashtags": ["#...", "#..."]
}}
Make 3-5 scenes totalling about {body.duration} seconds. Keep voiceover natural and spoken. b_roll_prompt in English."""
    try:
        data = await llm.generate_json(system, prompt)
    except Exception as e:
        logger.error(f"video script gen failed: {e}")
        raise HTTPException(status_code=502, detail="AI generation failed. Please try again.")
    rec = {
        "id": nid(), "topic": body.topic, "language": body.language.upper(),
        "duration": body.duration, "script": data, "created_at": now_iso(),
    }
    await db.video_scripts.insert_one({**rec})
    rec.pop("_id", None)
    return rec


@api.get("/video/scripts")
async def list_scripts(user: dict = Depends(require_user)):
    items = await db.video_scripts.find({}, {"_id": 0}).sort("created_at", -1).to_list(200)
    return {"items": items}


@api.delete("/video/scripts/{sid}")
async def delete_script(sid: str, user: dict = Depends(require_user)):
    await db.video_scripts.delete_one({"id": sid})
    return {"ok": True}


# ---------- social ----------
@api.post("/social/calendar")
async def social_calendar(body: SocialCalendarIn, user: dict = Depends(require_user)):
    system = (
        "You are a social media strategist for Bürokratix, an app helping immigrants navigate German bureaucracy. "
        "Brand voice: calm, editorial, warm, helpful, minimal. Return strict JSON only."
    )
    tr = "Also include a Turkish translation of the post copy in a 'copy_tr' field." if body.include_turkish else "Set 'copy_tr' to an empty string."
    focus = f"Extra focus this week: {body.focus}." if body.focus else ""
    prompt = f"""Create a 7-day social media content calendar for Instagram, LinkedIn and TikTok for Bürokratix.
Rotate topics across: app feature highlight, user pain point, German bureaucracy tip, community stat.
{tr} {focus}
Return JSON: {{ "days": [
  {{"day": 1, "weekday": "Monday", "platform": "Instagram", "topic_type": "...", "copy": "English post copy",
    "copy_tr": "...", "hashtags": ["#..."], "best_time": "e.g. 18:30 CET"}}
] }}
Exactly 7 day objects, rotate platforms and topic types. Keep copy concise and scroll-stopping."""
    try:
        data = await llm.generate_json(system, prompt)
    except Exception as e:
        logger.error(f"social gen failed: {e}")
        raise HTTPException(status_code=502, detail="AI generation failed. Please try again.")
    rec = {"id": nid(), "days": data.get("days", []), "created_at": now_iso()}
    await db.social_calendars.insert_one({**rec})
    rec.pop("_id", None)
    return rec


@api.get("/social/calendar")
async def get_calendar(user: dict = Depends(require_user)):
    item = await db.social_calendars.find_one({}, {"_id": 0}, sort=[("created_at", -1)])
    return item or {"days": []}


# ---------- reviews ----------
@api.post("/reviews/upload")
async def reviews_upload(file: UploadFile = File(...), user: dict = Depends(require_user)):
    content = (await file.read()).decode("utf-8", errors="ignore")
    reader = csv.DictReader(io.StringIO(content))
    rows = list(reader)
    if not rows:
        # maybe single column no header
        reader2 = csv.reader(io.StringIO(content))
        rows = [{"email": r[0]} for r in reader2 if r and "@" in r[0]]
    created = []
    for r in rows:
        email = (r.get("email") or r.get("Email") or r.get("EMAIL") or "").strip()
        name = (r.get("name") or r.get("Name") or "").strip()
        if "@" not in email:
            continue
        if await db.review_requests.find_one({"email": email.lower()}):
            continue
        rec = {
            "id": nid(), "email": email.lower(), "name": name or email.split("@")[0],
            "status": "pending", "generated_email": None, "platform_link": None,
            "created_at": now_iso(), "sent_at": None,
        }
        await db.review_requests.insert_one({**rec})
        rec.pop("_id", None)
        created.append(rec)
    return {"imported": len(created), "items": created}


@api.post("/reviews/{rid}/generate")
async def reviews_generate(rid: str, user: dict = Depends(require_user)):
    rec = await db.review_requests.find_one({"id": rid}, {"_id": 0})
    if not rec:
        raise HTTPException(status_code=404, detail="Not found")
    system = "You write short, warm, personal app-review request emails for Bürokratix. Return strict JSON only."
    prompt = f"""Write a personalized 'please leave a review' email for user '{rec['name']}'.
Return JSON: {{"subject": "...", "body_html": "short friendly HTML body, mention Bürokratix helped with German bureaucracy, ask for an App Store / Play Store review"}}.
Keep it under 90 words, warm and genuine."""
    try:
        data = await llm.generate_json(system, prompt)
    except Exception as e:
        raise HTTPException(status_code=502, detail="AI generation failed")
    await db.review_requests.update_one({"id": rid}, {"$set": {"generated_email": data, "status": "ready"}})
    rec.update({"generated_email": data, "status": "ready"})
    return rec


@api.post("/reviews/{rid}/send")
async def reviews_send(rid: str, user: dict = Depends(require_user)):
    rec = await db.review_requests.find_one({"id": rid}, {"_id": 0})
    if not rec:
        raise HTTPException(status_code=404, detail="Not found")
    gen = rec.get("generated_email")
    if not gen:
        raise HTTPException(status_code=400, detail="Generate the email first")
    review_link = "https://apps.apple.com/app/id000000000?action=write-review"
    body = gen.get("body_html", "") + f'<br/><br/><a href="{review_link}">Leave a review</a>'
    html = sd.brand_email_wrapper("A quick favour?", body, "Leave a review", review_link)
    result = await emailer.send_email(rec["email"], gen.get("subject", "Leave a review"), html)
    status = "sent" if result["status"] in ("sent", "simulated") else "failed"
    await db.review_requests.update_one({"id": rid}, {"$set": {"status": status, "sent_at": now_iso(), "simulated": result.get("simulated", True)}})
    return {"ok": True, "status": status, "simulated": result.get("simulated", True)}


@api.get("/reviews")
async def reviews_list(user: dict = Depends(require_user)):
    items = await db.review_requests.find({}, {"_id": 0}).sort("created_at", -1).to_list(2000)
    return {"items": items}


# ---------- house finder ----------
@api.get("/house/listings")
async def house_listings(user: dict = Depends(require_user)):
    items = await db.house_listings.find({}, {"_id": 0}).sort("deal_score", -1).to_list(200)
    if not items:
        items = await _scan_house(12)
    return {"items": items, "good_deals": len([i for i in items if i["is_good_deal"]])}


async def _scan_house(n=12):
    listings = sd.generate_listings(n)
    for l in listings:
        l["id"] = nid()
        l["scanned_at"] = now_iso()
    await db.house_listings.delete_many({})
    await db.house_listings.insert_many([{**l} for l in listings])
    return [{k: v for k, v in l.items() if k != "_id"} for l in listings]


@api.post("/house/scan")
async def house_scan(user: dict = Depends(require_user)):
    items = await _scan_house(14)
    return {"items": items, "good_deals": len([i for i in items if i["is_good_deal"]])}


@api.get("/house/settings")
async def house_get_settings(user: dict = Depends(require_user)):
    s = await db.house_settings.find_one({}, {"_id": 0})
    if not s:
        s = {"email": os.environ.get("DIGEST_EMAIL", user["email"]), "min_deal_score": 65, "max_price": 1500, "districts": []}
        await db.house_settings.insert_one({**s, "id": nid()})
        s.pop("_id", None)
    return s


@api.put("/house/settings")
async def house_set_settings(body: HouseSettings, user: dict = Depends(require_user)):
    await db.house_settings.update_one({}, {"$set": body.model_dump()}, upsert=True)
    return body.model_dump()


@api.post("/house/digest")
async def house_digest(user: dict = Depends(require_user)):
    settings = await db.house_settings.find_one({}, {"_id": 0}) or {"email": os.environ.get("DIGEST_EMAIL", user["email"]), "min_deal_score": 65, "max_price": 1500}
    items = await db.house_listings.find({}, {"_id": 0}).sort("deal_score", -1).to_list(200)
    if not items:
        items = await _scan_house(14)
    deals = [i for i in items if i["deal_score"] >= settings.get("min_deal_score", 65) and i["price"] <= settings.get("max_price", 999999)]
    if settings.get("districts"):
        deals = [i for i in deals if i["district"] in settings["districts"]]
    rows = ""
    for d in deals[:12]:
        rows += f"""<tr><td style="padding:12px 0;border-bottom:1px solid rgba(15,15,15,0.08);">
        <strong style="font-family:Georgia,serif;font-size:16px;color:#0F0F0F;">{d['title']}</strong><br/>
        <span style="font-family:Arial,sans-serif;color:#4A4D49;font-size:13px;">{d['district']} · {d['rooms']} rooms · {int(d['size_sqm'])}m² · €{d['price']} (€{d['price_per_sqm']}/m²) · {d['source']}</span><br/>
        <span style="font-family:Arial,sans-serif;color:#0F3823;font-size:12px;font-weight:bold;">Deal score {d['deal_score']}/100</span> · <a href="{d['url']}" style="color:#0F3823;font-size:12px;">View listing</a></td></tr>"""
    body_html = f"We found <strong>{len(deals)}</strong> good deals in Berlin matching your filters.<table width='100%' style='margin-top:16px'>{rows}</table>"
    html = sd.brand_email_wrapper("Your Berlin housing digest", body_html)
    result = await emailer.send_email(settings["email"], f"{len(deals)} good Berlin housing deals", html)
    rec = {
        "id": nid(), "email": settings["email"], "deals_count": len(deals),
        "status": "sent" if result["status"] in ("sent", "simulated") else "failed",
        "simulated": result.get("simulated", True), "created_at": now_iso(),
    }
    await db.house_digests.insert_one({**rec})
    rec.pop("_id", None)
    return rec


@api.get("/house/digests")
async def house_digests(user: dict = Depends(require_user)):
    items = await db.house_digests.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return {"items": items}


# ---------- analytics ----------
@api.get("/analytics/overview")
async def analytics_overview(user: dict = Depends(require_user)):
    waitlist_count = await db.waitlist.count_documents({})
    sends = await db.email_sends.find({}, {"_id": 0}).to_list(5000)
    sent = [s for s in sends if s["status"] == "sent"]
    opened = [s for s in sent if s.get("opened")]
    videos = await db.video_scripts.count_documents({})
    cal = await db.social_calendars.find_one({}, {"_id": 0}, sort=[("created_at", -1)])
    posts_week = len(cal.get("days", [])) if cal else 0
    good_deals = await db.house_listings.count_documents({"is_good_deal": True})
    # signups timeseries
    wl = await db.waitlist.find({}, {"_id": 0, "created_at": 1}).to_list(5000)
    buckets = {}
    for it in wl:
        day = (it.get("created_at") or "")[:10]
        if day:
            buckets[day] = buckets.get(day, 0) + 1
    series = [{"date": d, "signups": c} for d, c in sorted(buckets.items())]
    return {
        "waitlist_count": waitlist_count,
        "emails_sent": len(sent),
        "open_rate": round(len(opened) / len(sent) * 100, 1) if sent else 0,
        "videos_generated": videos,
        "posts_scheduled": posts_week,
        "good_deals": good_deals,
        "signups_series": series,
        "email_provider_live": emailer.email_enabled(),
    }


app.include_router(api)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


async def seed_demo_waitlist():
    if await db.waitlist.count_documents({}) > 0:
        return
    import random
    base = str  # noqa
    locales = ["EN", "TR", "AR", "UK", "RU", "DE"]
    now = datetime.now(timezone.utc)
    docs = []
    for i in range(46):
        day_offset = random.randint(0, 13)
        created = now - timedelta(days=day_offset, hours=random.randint(0, 23))
        docs.append({
            "id": nid(),
            "email": f"newcomer{i+1}@example.com",
            "locale": random.choice(locales),
            "created_at": created.isoformat(),
        })
    await db.waitlist.insert_many(docs)
    logger.info("Seeded %d demo waitlist signups", len(docs))


@app.on_event("startup")
async def startup():
    await authmod.seed_admin(db)
    await seed_templates()
    await seed_demo_waitlist()
    try:
        await db.waitlist.create_index("email", unique=True)
    except Exception:
        pass
    logger.info("Bürokratix backend ready. Email provider live: %s", emailer.email_enabled())


@app.on_event("shutdown")
async def shutdown():
    client.close()
