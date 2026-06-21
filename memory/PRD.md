# Bürokratix Marketing Console — PRD

## Original Problem
Full-stack marketing automation app for Bürokratix (AI app helping immigrants navigate German bureaucracy). Single-user (owner: Berke Tunay Aslan, Berlin). Plus a Berlin House Finder that scores housing deals and emails the best ones.

## Architecture
- Frontend: React + Tailwind (editorial ink/cream/deep-green aesthetic, Cormorant Garamond + Outfit). JWT in localStorage (`bx_token`).
- Backend: FastAPI + MongoDB. Modules: server.py, auth.py (JWT+bcrypt), llm.py (Claude Sonnet 4.6 via Emergent key), emailer.py (Resend or simulated), sample_data.py (templates + Berlin listing generator).
- AI: claude-sonnet-4-6 via EMERGENT_LLM_KEY (emergentintegrations).
- Email: Resend if RESEND_API_KEY set, otherwise SIMULATED with full tracking.

## User Persona
Berke — solo founder marketing an immigrant-focused app; needs to run waitlist emails, generate ad scripts/social content, request reviews, watch waitlist growth, and get Berlin housing deals by email.

## Implemented (2026-06-21)
- Single-user admin auth (login/logout, protected routes). Creds in /app/memory/test_credentials.md.
- Email Automation: 3 branded drip templates (Day 0/3/7), editor + live preview, test send, broadcast to waitlist, drip enrollment on signup, open/click tracking pixels, stats.
- Public waitlist endpoint POST /api/v1/waitlist (email, locale) → subscriber + auto welcome + scheduled drip.
- Video Ad Generator: topic + language (EN/TR/AR/UK/RU/DE) + duration → Claude script with headline, scenes, B-roll prompts, captions, hashtags; saved history; 9:16 green preview.
- Social Scheduler: 7-day calendar (IG/LinkedIn/TikTok) with copy (+TR), hashtags, best time, copy-to-clipboard.
- App Store Reviews: CSV upload → personalized AI review-request emails → send + status.
- Analytics Dashboard: KPIs + waitlist signups-over-time area chart; email-provider live/simulated badge.
- House Finder: Berlin listing cards with deal scores, scan, digest settings, "email me the deals" digest.
- House Finder LIVE source (2026-06-21): pluggable source manager (house_sources.py). Real/legal source = Apify managed scraper Actors (ImmoScout24/WG-Gesucht) via run-sync-get-dataset-items REST + APIFY_TOKEN; labelled sample fallback when no token. UI shows source badge (Live·Apify / Sample feed).
- Daily auto-digest (2026-06-21): APScheduler hourly job sends the housing digest at a chosen Berlin hour and processes due drip emails. Endpoints /house/auto-run, /house/auto-status; UI toggle + hour + "Run now". Enabled by default @08:00 Europe/Berlin.

## Known Mocks / Limitations
- EMAIL SENDING IS SIMULATED (no Resend key) — recorded as sent; add RESEND_API_KEY to backend/.env to go live.
- HOUSE FINDER USES SAMPLE LISTINGS — real-site scraping is bot-protected; scoring + email pipeline is ready for live feeds.
- Video auto-render (Creatomate/JSON2Video) not wired — script/B-roll/caption export only.

## Backlog
- P0: Add Resend API key + verified sender domain to send real emails.
- P1: Connect a real housing data source/feed; scheduled (cron) auto-digest + drip processing.
- P1: Auto-render vertical video via Creatomate/JSON2Video.
- P2: Multi-language email templates; LinkedIn/IG direct publishing; split server.py into routers; explicit CORS origins for production.

## Next Tasks
- Obtain Resend key → flip email to live.
- Decide a real/legal housing data source for House Finder.
