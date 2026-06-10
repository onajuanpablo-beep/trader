"""
Minimal SMTP email sender. Reads SMTP_HOST/SMTP_PORT/SMTP_USER/SMTP_PASS/
ALERT_EMAIL_TO/ALERT_EMAIL_FROM from the environment. Falls back to
SMTP_USER for the From: header if ALERT_EMAIL_FROM isn't set, and to
SMTP_USER for the To: header if ALERT_EMAIL_TO isn't set.

Returns False (and logs to stdout) if SMTP credentials are missing, so a
broken or absent .env doesn't blow up the alert pipeline — alerts are
still detected and persisted; only delivery is skipped.
"""
import logging
import os
import smtplib
import ssl
from email.message import EmailMessage

logger = logging.getLogger(__name__)


def _env(name: str, default: str | None = None) -> str | None:
    v = os.getenv(name, default)
    return v.strip() if isinstance(v, str) else v


def is_configured() -> bool:
    return bool(_env("SMTP_HOST") and _env("SMTP_USER") and _env("SMTP_PASS"))


def send_email(subject: str, body: str) -> bool:
    if not is_configured():
        logger.info("SMTP not configured (set SMTP_HOST/USER/PASS in .env); skipping send")
        return False

    host = _env("SMTP_HOST")
    port_raw = _env("SMTP_PORT", "587") or "587"
    try:
        port = int(port_raw)
    except ValueError:
        logger.warning("invalid SMTP_PORT=%r; skipping send", port_raw)
        return False
    user = _env("SMTP_USER")
    password = _env("SMTP_PASS")
    sender = _env("ALERT_EMAIL_FROM") or user
    recipient = _env("ALERT_EMAIL_TO") or user

    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.set_content(body)

    ctx = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=ctx, timeout=30) as s:
            s.login(user, password)
            s.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=30) as s:
            s.starttls(context=ctx)
            s.login(user, password)
            s.send_message(msg)
    logger.info("sent: %r -> %s", subject, recipient)
    return True
