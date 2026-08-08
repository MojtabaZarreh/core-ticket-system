import resend
from core.config import settings

def send_email_in_background(user_email: str, verify_code: int) -> None:
    resend.api_key = settings.RESEND_API_KEY

    params: resend.Emails.SendParams = {
        "from": "Acme <onboarding@resend.dev>",
        "to": [f"{user_email}"],
        "subject": "hello world",
        "html": f"<strong>{verify_code}</strong>",
    }

    resend.Emails.send(params)
    
 