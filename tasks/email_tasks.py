import resend
from core.config import settings
from core.logger import logger

def send_email_in_background(user_email: str, verify_code: int) -> None:
    resend.api_key = settings.RESEND_API_KEY

    params: resend.Emails.SendParams = {
        "from": "Acme <onboarding@resend.dev>",
        "to": [f"{user_email}"],
        "subject": "hello world",
        "html": f"<strong>{verify_code}</strong>",
    }

    try:
        resend.Emails.send(params)
    except Exception as exc:
        logger.warning("Could not send verification email: %s", type(exc).__name__)
