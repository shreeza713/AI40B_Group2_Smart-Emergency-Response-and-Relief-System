"""OTP generation and delivery helper for RespONZa."""

import secrets

from flask import current_app


def generate_otp_code(length: int = 6) -> str:
    """Generate a cryptographically random numeric OTP."""
    upper = 10 ** length
    return f"{secrets.randbelow(upper):0{length}d}"


def send_otp(phone: str | None, email: str | None, otp_code: str) -> dict:
    """Deliver an OTP via Twilio SMS when configured, else return local dev metadata."""
    sid = current_app.config.get("TWILIO_ACCOUNT_SID", "")
    token = current_app.config.get("TWILIO_AUTH_TOKEN", "")
    sms_from = current_app.config.get("TWILIO_SMS_FROM", "")

    if sid and token and sms_from and phone:
        try:
            from twilio.rest import Client

            client = Client(sid, token)
            client.messages.create(
                body=f"Your RespONZa verification code is {otp_code}. It expires in 10 minutes.",
                from_=sms_from,
                to=phone,
            )
            return {"delivered": True, "channel": "sms"}
        except Exception as exc:
            current_app.logger.warning("Twilio OTP delivery failed: %s", exc)

    current_app.logger.info(
        "RespONZa OTP for %s: %s", email or phone or "user", otp_code
    )
    return {"delivered": False, "channel": "local", "dev_otp": otp_code}
