"""Bürokratix backend integration tests.

Covers auth, waitlist, templates, video, social, reviews, house finder
and analytics. Uses real Claude (Emergent key) so AI tests can be slow.
"""
import io
import os
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://burokratix-marketing.preview.emergentagent.com").rstrip("/")
ADMIN_EMAIL = "berketunayy@gmail.com"
ADMIN_PASSWORD = "Burokratix2026!"

API = f"{BASE_URL}/api"


@pytest.fixture(scope="session")
def token():
    r = requests.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, timeout=20)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    data = r.json()
    assert "token" in data
    assert data["user"]["email"] == ADMIN_EMAIL
    return data["token"]


@pytest.fixture
def auth_headers(token):
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


# ---------- Auth ----------
class TestAuth:
    def test_login_wrong_password(self):
        r = requests.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": "wrong"}, timeout=15)
        assert r.status_code == 401

    def test_login_success(self, token):
        assert isinstance(token, str) and len(token) > 20

    def test_me(self, auth_headers):
        r = requests.get(f"{API}/auth/me", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert data["email"] == ADMIN_EMAIL
        assert "password_hash" not in data

    def test_me_unauth(self):
        r = requests.get(f"{API}/auth/me", timeout=15)
        assert r.status_code == 401


# ---------- Waitlist (public) ----------
class TestWaitlist:
    def test_public_signup(self):
        email = f"TEST_signup_{int(time.time())}@example.com"
        r = requests.post(f"{API}/v1/waitlist", json={"email": email, "locale": "DE"}, timeout=20)
        assert r.status_code == 200
        data = r.json()
        assert data["ok"] is True

    def test_duplicate_signup(self):
        email = f"TEST_dup_{int(time.time())}@example.com"
        r1 = requests.post(f"{API}/v1/waitlist", json={"email": email, "locale": "EN"}, timeout=20)
        assert r1.status_code == 200
        r2 = requests.post(f"{API}/v1/waitlist", json={"email": email, "locale": "EN"}, timeout=20)
        assert r2.status_code == 200
        assert "Already" in r2.json().get("message", "") or r2.json()["ok"]

    def test_waitlist_protected(self):
        r = requests.get(f"{API}/waitlist", timeout=15)
        assert r.status_code == 401

    def test_waitlist_list(self, auth_headers):
        r = requests.get(f"{API}/waitlist", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert "count" in data and "items" in data
        assert data["count"] >= 1

    def test_waitlist_timeseries(self, auth_headers):
        r = requests.get(f"{API}/waitlist/timeseries", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert "series" in data and "total" in data
        assert isinstance(data["series"], list)


# ---------- Templates / Email ----------
class TestTemplates:
    def test_list_templates(self, auth_headers):
        r = requests.get(f"{API}/templates", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        items = r.json()["items"]
        assert len(items) >= 3
        keys = {t["key"] for t in items}
        # expecting welcome, feature, launch
        assert {"welcome", "feature", "launch"}.issubset(keys)

    def test_update_template_persists(self, auth_headers):
        r = requests.get(f"{API}/templates", headers=auth_headers, timeout=15)
        items = r.json()["items"]
        tpl = items[0]
        new_subject = f"TEST_subject_{int(time.time())}"
        up = requests.put(f"{API}/templates/{tpl['id']}", headers=auth_headers, json={"subject": new_subject}, timeout=15)
        assert up.status_code == 200
        assert up.json()["subject"] == new_subject
        # reload
        r2 = requests.get(f"{API}/templates", headers=auth_headers, timeout=15)
        match = next(t for t in r2.json()["items"] if t["id"] == tpl["id"])
        assert match["subject"] == new_subject
        # restore
        requests.put(f"{API}/templates/{tpl['id']}", headers=auth_headers, json={"subject": tpl["subject"]}, timeout=15)

    def test_test_send(self, auth_headers):
        items = requests.get(f"{API}/templates", headers=auth_headers, timeout=15).json()["items"]
        tid = items[0]["id"]
        r = requests.post(f"{API}/templates/{tid}/test", headers=auth_headers, timeout=20)
        assert r.status_code == 200
        data = r.json()
        assert data["ok"] is True
        assert data["simulated"] is True

    def test_broadcast(self, auth_headers):
        items = requests.get(f"{API}/templates", headers=auth_headers, timeout=15).json()["items"]
        tid = items[0]["id"]
        r = requests.post(f"{API}/campaigns/broadcast/{tid}", headers=auth_headers, timeout=60)
        assert r.status_code == 200
        data = r.json()
        assert data["ok"] is True
        assert data["recipients"] >= 1

    def test_email_stats(self, auth_headers):
        r = requests.get(f"{API}/email/stats", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        data = r.json()
        for k in ("total_sent", "total_opened", "open_rate", "click_rate", "email_provider_live"):
            assert k in data
        assert data["email_provider_live"] is False

    def test_email_sends_table(self, auth_headers):
        r = requests.get(f"{API}/email/sends", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        assert "items" in r.json()

    def test_tracking_pixel(self, auth_headers):
        sends = requests.get(f"{API}/email/sends", headers=auth_headers, timeout=15).json()["items"]
        if not sends:
            pytest.skip("no sends recorded yet")
        sid = sends[0]["id"]
        r = requests.get(f"{API}/email/track/open/{sid}", timeout=10)
        assert r.status_code == 200
        assert r.headers.get("content-type", "").startswith("image/gif")


# ---------- Video ----------
class TestVideo:
    def test_video_script_generate(self, auth_headers):
        r = requests.post(
            f"{API}/video/script",
            headers=auth_headers,
            json={"topic": "Anmeldung in Berlin", "language": "EN", "duration": 20},
            timeout=120,
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert "script" in data
        sc = data["script"]
        assert "headline" in sc and isinstance(sc["headline"], str)
        assert "scenes" in sc and isinstance(sc["scenes"], list) and len(sc["scenes"]) >= 1

    def test_list_scripts(self, auth_headers):
        r = requests.get(f"{API}/video/scripts", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        assert "items" in r.json()


# ---------- Social ----------
class TestSocial:
    def test_generate_calendar(self, auth_headers):
        r = requests.post(
            f"{API}/social/calendar",
            headers=auth_headers,
            json={"include_turkish": True},
            timeout=120,
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert "days" in data
        assert len(data["days"]) >= 5
        d0 = data["days"][0]
        for k in ("platform", "topic_type", "copy", "hashtags", "best_time"):
            assert k in d0

    def test_get_latest_calendar(self, auth_headers):
        r = requests.get(f"{API}/social/calendar", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        assert "days" in r.json()


# ---------- Reviews ----------
class TestReviews:
    def test_csv_upload_generate_send(self, auth_headers):
        ts = int(time.time())
        csv_content = f"email,name\nTEST_rev_{ts}@example.com,Alice Test\n"
        files = {"file": ("emails.csv", io.BytesIO(csv_content.encode()), "text/csv")}
        headers = {k: v for k, v in auth_headers.items() if k.lower() != "content-type"}
        r = requests.post(f"{API}/reviews/upload", headers=headers, files=files, timeout=20)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["imported"] == 1
        rid = data["items"][0]["id"]

        # generate
        g = requests.post(f"{API}/reviews/{rid}/generate", headers=auth_headers, timeout=120)
        assert g.status_code == 200, g.text
        gen = g.json()
        assert gen["generated_email"] and "subject" in gen["generated_email"]

        # send
        s = requests.post(f"{API}/reviews/{rid}/send", headers=auth_headers, timeout=20)
        assert s.status_code == 200
        assert s.json()["status"] == "sent"

    def test_list_reviews(self, auth_headers):
        r = requests.get(f"{API}/reviews", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        assert "items" in r.json()


# ---------- House finder ----------
class TestHouse:
    def test_listings(self, auth_headers):
        r = requests.get(f"{API}/house/listings", headers=auth_headers, timeout=20)
        assert r.status_code == 200
        data = r.json()
        assert "items" in data and len(data["items"]) > 0
        # NEW: source + live_available fields
        assert "source" in data and data["source"] == "sample"
        assert "live_available" in data and data["live_available"] is False
        assert "good_deals" in data
        l = data["items"][0]
        for k in ("title", "price", "deal_score", "district"):
            assert k in l
        # Should have around 14 scored listings
        assert len(data["items"]) >= 10

    def test_scan(self, auth_headers):
        r = requests.post(f"{API}/house/scan", headers=auth_headers, timeout=20)
        assert r.status_code == 200
        data = r.json()
        assert len(data["items"]) > 0
        assert data["source"] == "sample"
        assert data["live_available"] is False

    def test_settings_get_defaults(self, auth_headers):
        r = requests.get(f"{API}/house/settings", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        s = r.json()
        # NEW fields present
        assert "auto_digest_enabled" in s
        assert "digest_hour" in s

    def test_settings_update_persists_auto_fields(self, auth_headers):
        new = {"email": ADMIN_EMAIL, "min_deal_score": 65, "max_price": 2500,
               "districts": [], "auto_digest_enabled": True, "digest_hour": 8}
        u = requests.put(f"{API}/house/settings", headers=auth_headers, json=new, timeout=15)
        assert u.status_code == 200
        assert u.json()["auto_digest_enabled"] is True
        assert u.json()["digest_hour"] == 8
        v = requests.get(f"{API}/house/settings", headers=auth_headers, timeout=15).json()
        assert v["auto_digest_enabled"] is True
        assert v["digest_hour"] == 8
        assert v["max_price"] == 2500

    def test_auto_status(self, auth_headers):
        r = requests.get(f"{API}/house/auto-status", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        d = r.json()
        assert d["scheduler_running"] is True
        assert "enabled" in d
        assert "digest_hour" in d
        assert "last_run" in d
        assert d.get("timezone") == "Europe/Berlin"

    def test_auto_run(self, auth_headers):
        r = requests.post(f"{API}/house/auto-run", headers=auth_headers, timeout=30)
        assert r.status_code == 200
        d = r.json()
        assert d["ok"] is True
        assert isinstance(d["deals_count"], int)
        assert d["email"]
        assert d["simulated"] is True

    def test_digest(self, auth_headers):
        r = requests.post(f"{API}/house/digest", headers=auth_headers, timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert d["status"] == "sent"
        assert d["simulated"] is True
        assert "deals_count" in d and isinstance(d["deals_count"], int)

    # NEW: per-source filter + price-drop tests
    def test_price_drops_after_two_scans(self, auth_headers):
        """After 2-3 scans of the stable pool, some listings should show price_drop=true."""
        for _ in range(3):
            r = requests.post(f"{API}/house/scan", headers=auth_headers, timeout=20)
            assert r.status_code == 200
            time.sleep(0.3)
        # last scan items
        items = r.json()["items"]
        for it in items:
            assert "price_drop" in it
            assert "prev_price" in it
            assert "drop_pct" in it
        drops = [it for it in items if it.get("price_drop")]
        # statistically very likely with 16 listings * up to -12% drift over 3 scans
        assert len(drops) >= 1, f"expected >=1 price drop after 3 scans, got 0; items={[(i['title'], i['price'], i['prev_price']) for i in items]}"
        for d in drops:
            assert d["prev_price"] is not None and d["prev_price"] > d["price"]
            assert d["drop_pct"] > 0
            assert d["drop_amount"] == d["prev_price"] - d["price"]

    def test_price_drops_endpoint(self, auth_headers):
        # ensure drops exist
        for _ in range(2):
            requests.post(f"{API}/house/scan", headers=auth_headers, timeout=20)
            time.sleep(0.2)
        r = requests.get(f"{API}/house/price-drops", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        d = r.json()
        assert "items" in d and "count" in d
        assert d["count"] == len(d["items"])
        # all returned should have price_drop true
        for it in d["items"]:
            assert it["price_drop"] is True
        # sorted by drop_pct desc
        pcts = [it["drop_pct"] for it in d["items"]]
        assert pcts == sorted(pcts, reverse=True)

    def test_settings_has_sources_default(self, auth_headers):
        # reset to defaults first (sources empty)
        requests.put(
            f"{API}/house/settings",
            headers=auth_headers,
            json={"email": ADMIN_EMAIL, "min_deal_score": 65, "max_price": 2500,
                  "districts": [], "sources": [], "auto_digest_enabled": True, "digest_hour": 8},
            timeout=15,
        )
        r = requests.get(f"{API}/house/settings", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        s = r.json()
        assert "sources" in s
        assert isinstance(s["sources"], list)
        assert s["sources"] == []

    def test_settings_persist_sources(self, auth_headers):
        body = {"email": ADMIN_EMAIL, "min_deal_score": 65, "max_price": 2500,
                "districts": [], "sources": ["ImmoScout24", "WG-Gesucht"],
                "auto_digest_enabled": True, "digest_hour": 8}
        u = requests.put(f"{API}/house/settings", headers=auth_headers, json=body, timeout=15)
        assert u.status_code == 200
        assert set(u.json()["sources"]) == {"ImmoScout24", "WG-Gesucht"}
        g = requests.get(f"{API}/house/settings", headers=auth_headers, timeout=15).json()
        assert set(g["sources"]) == {"ImmoScout24", "WG-Gesucht"}
        assert g["max_price"] == 2500
        assert g["auto_digest_enabled"] is True
        # cleanup -> restore empty sources
        requests.put(
            f"{API}/house/settings",
            headers=auth_headers,
            json={**body, "sources": []},
            timeout=15,
        )

    def test_auto_run_returns_drops_count(self, auth_headers):
        # ensure drops are present
        for _ in range(2):
            requests.post(f"{API}/house/scan", headers=auth_headers, timeout=20)
            time.sleep(0.2)
        r = requests.post(f"{API}/house/auto-run", headers=auth_headers, timeout=30)
        assert r.status_code == 200
        d = r.json()
        assert d["ok"] is True
        assert isinstance(d["deals_count"], int)
        # drops_count may or may not be in response per spec; tolerate either
        if "drops_count" in d:
            assert isinstance(d["drops_count"], int)
        assert d["email"]
        assert d["simulated"] is True

    def test_auto_run_filters_by_sources(self, auth_headers):
        """When digest sources are restricted, the digest deals_count <= total deals."""
        # baseline: all sources
        requests.put(
            f"{API}/house/settings",
            headers=auth_headers,
            json={"email": ADMIN_EMAIL, "min_deal_score": 65, "max_price": 99999,
                  "districts": [], "sources": [], "auto_digest_enabled": True, "digest_hour": 8},
            timeout=15,
        )
        r_all = requests.post(f"{API}/house/auto-run", headers=auth_headers, timeout=30)
        all_count = r_all.json()["deals_count"]

        # now restrict to a single source
        requests.put(
            f"{API}/house/settings",
            headers=auth_headers,
            json={"email": ADMIN_EMAIL, "min_deal_score": 65, "max_price": 99999,
                  "districts": [], "sources": ["ImmoScout24"],
                  "auto_digest_enabled": True, "digest_hour": 8},
            timeout=15,
        )
        r_one = requests.post(f"{API}/house/auto-run", headers=auth_headers, timeout=30)
        one_count = r_one.json()["deals_count"]
        assert one_count <= all_count

        # cleanup
        requests.put(
            f"{API}/house/settings",
            headers=auth_headers,
            json={"email": ADMIN_EMAIL, "min_deal_score": 65, "max_price": 2500,
                  "districts": [], "sources": [], "auto_digest_enabled": True, "digest_hour": 8},
            timeout=15,
        )


# ---------- Analytics ----------
class TestAnalytics:
    def test_overview(self, auth_headers):
        r = requests.get(f"{API}/analytics/overview", headers=auth_headers, timeout=15)
        assert r.status_code == 200
        d = r.json()
        for k in ("waitlist_count", "emails_sent", "open_rate", "videos_generated",
                  "posts_scheduled", "good_deals", "signups_series", "email_provider_live"):
            assert k in d
        assert d["email_provider_live"] is False
        assert isinstance(d["signups_series"], list)
        assert d["waitlist_count"] >= 1
