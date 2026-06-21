import random
from datetime import datetime, timezone, timedelta

INK = "#0F0F0F"
CREAM = "#F5EEE6"
GREEN = "#0F3823"


def brand_email_wrapper(title: str, body_html: str, cta_text: str = "", cta_url: str = "") -> str:
    cta = ""
    if cta_text and cta_url:
        cta = f"""
        <tr><td style="padding:8px 0 28px 0;">
          <a href="{cta_url}" style="background:{GREEN};color:{CREAM};text-decoration:none;
             padding:14px 28px;border-radius:4px;font-family:Georgia,serif;font-size:15px;
             letter-spacing:0.5px;display:inline-block;">{cta_text}</a>
        </td></tr>"""
    return f"""<!doctype html><html><body style="margin:0;padding:0;background:{CREAM};">
<table width="100%" cellpadding="0" cellspacing="0" style="background:{CREAM};padding:40px 0;">
<tr><td align="center">
<table width="560" cellpadding="0" cellspacing="0" style="background:#FFFFFF;border:1px solid rgba(15,15,15,0.08);border-radius:6px;overflow:hidden;">
  <tr><td style="background:{GREEN};padding:28px 36px;">
    <span style="font-family:Georgia,'Times New Roman',serif;color:{CREAM};font-size:22px;letter-spacing:1px;">Bürokratix</span>
    <div style="font-family:Arial,sans-serif;color:rgba(245,238,230,0.7);font-size:11px;letter-spacing:2px;text-transform:uppercase;margin-top:6px;">German bureaucracy, made quiet.</div>
  </td></tr>
  <tr><td style="padding:36px;">
    <table width="100%" cellpadding="0" cellspacing="0">
      <tr><td style="font-family:Georgia,serif;color:{INK};font-size:26px;line-height:1.25;padding-bottom:18px;">{title}</td></tr>
      <tr><td style="font-family:Arial,sans-serif;color:#4A4D49;font-size:15px;line-height:1.7;padding-bottom:24px;">{body_html}</td></tr>
      {cta}
    </table>
  </td></tr>
  <tr><td style="padding:24px 36px;border-top:1px solid rgba(15,15,15,0.08);font-family:Arial,sans-serif;color:#9a9a9a;font-size:12px;line-height:1.6;">
    Bürokratix · Berke Tunay Aslan · Berlin<br/>
    <a href="https://burokratix.app" style="color:#9a9a9a;">burokratix.app</a> · You receive this because you joined the waitlist.
  </td></tr>
</table>
</td></tr></table></body></html>"""


DEFAULT_TEMPLATES = [
    {
        "key": "welcome",
        "name": "Day 0 — Welcome",
        "day": 0,
        "subject": "Welcome to Bürokratix — bureaucracy, made quiet.",
        "title": "You're on the list.",
        "body": "Thank you for joining the Bürokratix waitlist. We're building the calmest way to handle German bureaucracy — Anmeldung, Krankenkasse, Steuer-ID — in your language.<br/><br/>We'll send you a few short notes before launch. No noise, just the essentials.",
        "cta_text": "Visit burokratix.app",
        "cta_url": "https://burokratix.app",
    },
    {
        "key": "feature",
        "name": "Day 3 — Feature highlight",
        "day": 3,
        "subject": "Anmeldung without the panic",
        "title": "One less thing to fear.",
        "body": "Registering your address (Anmeldung) is the first wall every newcomer hits. Bürokratix walks you through it step by step — which form, which office, what to bring — translated and explained.<br/><br/>No more guessing at German forms at midnight.",
        "cta_text": "See how it works",
        "cta_url": "https://burokratix.app",
    },
    {
        "key": "launch",
        "name": "Day 7 — Launch invite",
        "day": 7,
        "subject": "Bürokratix is live — your early invite",
        "title": "It's time.",
        "body": "As an early supporter, you get first access to Bürokratix on iOS and Android. Set up your profile, pick your tasks, and let the bureaucracy go quiet.",
        "cta_text": "Get the app",
        "cta_url": "https://burokratix.app",
    },
]

DISTRICTS = {
    "Mitte": 22.0, "Prenzlauer Berg": 21.5, "Kreuzberg": 20.5, "Friedrichshain": 19.5,
    "Neukölln": 17.0, "Charlottenburg": 18.5, "Wedding": 15.5, "Schöneberg": 18.0,
    "Lichtenberg": 14.0, "Treptow": 15.0, "Moabit": 16.5, "Tempelhof": 16.0,
}

SOURCES = ["ImmoScout24", "WG-Gesucht", "Kleinanzeigen", "Howoge", "Facebook Marketplace"]

_TITLES = [
    "Bright {r}-room flat near {d}", "Cozy {r}-Zimmer Wohnung in {d}", "Renovated apartment in {d}",
    "Sunny {r}-room with balcony, {d}", "Quiet {r}-Zimmer close to U-Bahn, {d}",
    "Charming Altbau {r}-room in {d}", "Modern {r}-room loft, {d}",
]

_IMAGES = [
    "https://images.unsplash.com/photo-1515829231605-2d8e4455af56?crop=entropy&cs=srgb&fm=jpg&q=85&w=900",
    "https://images.unsplash.com/photo-1530397828239-f3bf2ee629df?crop=entropy&cs=srgb&fm=jpg&q=85&w=900",
    "https://images.pexels.com/photos/37174430/pexels-photo-37174430.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
    "https://images.unsplash.com/photo-1502672260266-1c1ef2d93688?crop=entropy&cs=srgb&fm=jpg&q=85&w=900",
    "https://images.unsplash.com/photo-1493809842364-78817add7ffb?crop=entropy&cs=srgb&fm=jpg&q=85&w=900",
]


def generate_listings(n: int = 12):
    """Generate sample Berlin listings with deal scores.

    NOTE: sample data. Real source feeds (ImmoScout/WG-Gesucht/etc.) plug in here later.
    """
    listings = []
    now = datetime.now(timezone.utc)
    for _ in range(n):
        district = random.choice(list(DISTRICTS.keys()))
        avg_ppm = DISTRICTS[district]
        rooms = random.choice([1, 1, 2, 2, 2, 3, 3, 4])
        size = round(random.uniform(28, 95) + rooms * 8, 0)
        # market price with variance; some are genuine deals (below market)
        deviation = random.uniform(-0.38, 0.30)
        ppm = round(avg_ppm * (1 + deviation), 2)
        price = round(ppm * size)
        # deal score: lower price-per-sqm vs district avg = higher score
        ratio = ppm / avg_ppm
        score = max(0, min(100, round((1.3 - ratio) / 0.6 * 100)))
        source = random.choice(SOURCES)
        title = random.choice(_TITLES).format(r=rooms, d=district)
        listings.append({
            "source": source,
            "title": title,
            "district": district,
            "rooms": rooms,
            "size_sqm": size,
            "price": price,
            "price_per_sqm": ppm,
            "district_avg_ppm": avg_ppm,
            "deal_score": score,
            "is_good_deal": score >= 65,
            "url": f"https://www.{source.lower().replace(' ', '').replace('24','24').replace('-','')}.de/expose/{random.randint(100000,999999)}",
            "image": random.choice(_IMAGES),
            "posted_at": (now - timedelta(hours=random.randint(0, 72))).isoformat(),
        })
    listings.sort(key=lambda x: x["deal_score"], reverse=True)
    return listings


def generate_stable_pool(n=16):
    """A fixed pool of listings (stable listing_key/url) so price changes can be tracked across scans."""
    rnd = random.Random(42)
    pool = []
    districts = list(DISTRICTS.keys())
    for i in range(n):
        district = districts[i % len(districts)]
        avg = DISTRICTS[district]
        rooms = rnd.choice([1, 1, 2, 2, 2, 3, 3, 4])
        size = round(rnd.uniform(28, 95) + rooms * 8, 0)
        ppm0 = round(avg * (1 + rnd.uniform(-0.34, 0.26)), 2)
        price = round(ppm0 * size)
        source = SOURCES[i % len(SOURCES)]
        title = _TITLES[i % len(_TITLES)].format(r=rooms, d=district)
        key = f"https://www.{source.lower().replace(' ', '').replace('-', '')}.de/expose/{2000000 + i}"
        pool.append({
            "listing_key": key, "source": source, "title": title, "district": district,
            "rooms": rooms, "size": size, "price": price, "img_idx": i % len(_IMAGES),
        })
    return pool


def build_listing(base):
    """Build a full scored listing dict from a stable-pool base record."""
    size = base["size"]
    price = base["price"]
    ppm = round(price / size, 2)
    avg = DISTRICTS.get(base["district"], ppm)
    ratio = ppm / avg if avg else 1
    score = max(0, min(100, round((1.3 - ratio) / 0.6 * 100)))
    return {
        "source": base["source"], "title": base["title"], "district": base["district"],
        "rooms": base["rooms"], "size_sqm": size, "price": price, "price_per_sqm": ppm,
        "district_avg_ppm": avg, "deal_score": score, "is_good_deal": score >= 65,
        "url": base["listing_key"], "image": _IMAGES[base.get("img_idx", 0)],
        "posted_at": datetime.now(timezone.utc).isoformat(),
    }
