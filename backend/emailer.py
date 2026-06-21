import os
import asyncio
import logging

logger = logging.getLogger(__name__)


def email_enabled() -> bool:
    return bool(os.environ.get("RESEND_API_KEY", "").strip())


async def send_email(to_email: str, subject: str, html: str) -> dict:
    """Send via Resend if a key is configured, otherwise simulate.

    Returns a dict: {status, simulated, email_id, error}
    """
    if not email_enabled():
        logger.info(f"[SIMULATED EMAIL] to={to_email} subject={subject}")
        return {"status": "simulated", "simulated": True, "email_id": None, "error": None}

    try:
        import resend
        resend.api_key = os.environ["RESEND_API_KEY"]
        params = {
            "from": os.environ.get("SENDER_EMAIL", "onboarding@resend.dev"),
            "to": [to_email],
            "subject": subject,
            "html": html,
        }
        result = await asyncio.to_thread(resend.Emails.send, params)
        return {
            "status": "sent",
            "simulated": False,
            "email_id": result.get("id") if isinstance(result, dict) else None,
            "error": None,
        }
    except Exception as e:
        logger.error(f"Resend send failed: {e}")
        return {"status": "failed", "simulated": False, "email_id": None, "error": str(e)}
