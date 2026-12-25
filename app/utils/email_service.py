"""Brevo transactional email helper for RespONZa.

The email API key, sender address and sender name come from the environment
(BREVO_API_KEY, BREVO_SENDER_EMAIL, BREVO_SENDER_NAME). The sender address must
be a verified sender in the Brevo account, else Brevo rejects the request.
"""

import json
import urllib.error
import urllib.request

from flask import current_app

BREVO_ENDPOINT = "https://api.brevo.com/v3/smtp/email"
REQUEST_TIMEOUT = 15


def is_configured() -> bool:
    """True when the API key and the sender address are both present."""
    config = current_app.config
    return bool(config.get("BREVO_API_KEY") and config.get("BREVO_SENDER_EMAIL"))


def send_email(
    to_email: str,
    subject: str,
    html_content: str,
    text_content: str | None = None,
    to_name: str | None = None,
) -> dict:
    """Send one email through the Brevo API. Never raises."""
    recipient = (to_email or "").strip()
    if not recipient:
        return {"delivered": False, "channel": "email", "error": "Missing recipient"}

    if not is_configured():
        return {
            "delivered": False,
            "channel": "email",
            "error": "Brevo is not configured",
        }

    # Do not call the network from tests.
    if current_app.testing:
        return {"delivered": False, "channel": "email", "error": "Testing mode"}

    config = current_app.config
    payload = {
        "sender": {
            "name": config.get("BREVO_SENDER_NAME") or "RespONZa",
            "email": config.get("BREVO_SENDER_EMAIL"),
        },
        "to": [{"email": recipient, "name": to_name or recipient}],
        "subject": subject,
        "htmlContent": html_content,
    }
    if text_content:
        payload["textContent"] = text_content

    request = urllib.request.Request(
        BREVO_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "api-key": config.get("BREVO_API_KEY"),
            "accept": "application/json",
            "content-type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            response.read()
        return {"delivered": True, "channel": "email", "error": None}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")[:300]
        current_app.logger.warning(
            "Brevo email to %s failed (%s): %s", recipient, exc.code, detail
        )
        return {"delivered": False, "channel": "email", "error": detail}
    except Exception as exc:
        current_app.logger.warning("Brevo email to %s failed: %s", recipient, exc)
        return {"delivered": False, "channel": "email", "error": str(exc)}


def _otp_email_content(otp_code: str, purpose: str, minutes: int) -> tuple:
    """Build the subject, HTML body and plain text body of an OTP email."""
    if purpose == "reset":
        heading = "Reset your RespONZa password"
        intro = "Use this 6-digit code to set a new password for your RespONZa account."
    else:
        heading = "Verify your RespONZa account"
        intro = "Use this 6-digit code to verify your RespONZa account."

    subject = f"{heading} - code {otp_code}"

    html = f"""\
<div style="font-family:Arial,Helvetica,sans-serif;max-width:520px;margin:0 auto;padding:24px;color:#1f2d3d;">
  <h2 style="color:#344d83;margin:0 0 12px;">{heading}</h2>
  <p style="margin:0 0 16px;">{intro}</p>
  <p style="font-size:32px;letter-spacing:8px;font-weight:bold;background:#eef3fb;border-radius:10px;padding:16px 0;text-align:center;margin:0 0 16px;">{otp_code}</p>
  <p style="margin:0 0 16px;">This code expires in {minutes} minutes. Do not share it with anyone.</p>
  <p style="margin:0;font-size:13px;color:#5b6b7c;">If you did not request this code, ignore this email.</p>
  <p style="margin:24px 0 0;font-size:13px;color:#5b6b7c;">RespONZa - Emergency Response and Relief System</p>
</div>
"""

    text = (
        f"{heading}\n\n{intro}\n\nCode: {otp_code}\n\n"
        f"This code expires in {minutes} minutes. Do not share it with anyone.\n"
    )
    return subject, html, text


def send_otp_email(
    to_email: str, otp_code: str, purpose: str = "verify", minutes: int = 10
) -> dict:
    """Send an OTP code by email through Brevo."""
    subject, html, text = _otp_email_content(otp_code, purpose, minutes)
    return send_email(to_email, subject, html, text)
