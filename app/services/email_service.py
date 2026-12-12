"""SMTP email delivery helpers for password reset and username recovery."""

import smtplib
from email.message import EmailMessage

from utils.config_loader import get_setting


def _connect_smtp():
    smtp_host = get_setting("SMTP_HOST").strip()
    smtp_port = int(get_setting("SMTP_PORT", "587") or 587)
    smtp_user = get_setting("SMTP_USER").strip()
    smtp_pass = get_setting("SMTP_PASS").replace(" ", "").strip()

    if not all([smtp_host, smtp_user, smtp_pass]):
        raise ValueError("SMTP configuration is missing. Please configure it in the 'API Keys' page.")

    if smtp_port == 465:
        server = smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=15)
    else:
        server = smtplib.SMTP(smtp_host, smtp_port, timeout=15)

    try:
        server.ehlo()
        if smtp_port != 465:
            server.starttls()
            server.ehlo()
        server.login(smtp_user, smtp_pass)
        return server, smtp_user
    except (smtplib.SMTPAuthenticationError, smtplib.SMTPServerDisconnected) as exc:
        try:
            server.quit()
        except Exception:
            pass
        raise ValueError(
            "SMTP authentication failed. Please update your Gmail App Password in the 'API Keys' page."
        ) from exc


def test_smtp_connection() -> bool:
    """Verify configured SMTP credentials can authenticate successfully."""
    server, _ = _connect_smtp()
    try:
        return True
    finally:
        try:
            server.quit()
        except Exception:
            pass


def _send_email(to_email: str, subject: str, body: str) -> bool:
    server, smtp_user = _connect_smtp()
    msg = EmailMessage()
    msg.set_content(body)
    msg["Subject"] = subject
    msg["From"] = smtp_user
    msg["To"] = to_email

    try:
        server.send_message(msg)
        return True
    finally:
        try:
            server.quit()
        except Exception:
            pass


def send_reset_email(to_email: str, username: str, code: str) -> bool:
    """Send a 6-digit password reset verification code."""
    return _send_email(
        to_email=to_email,
        subject="Password Reset Code - AtlasMind AI",
        body=(
            f"Hello {username},\n\n"
            f"Your password reset code is: {code}\n\n"
            "If you did not request this, please ignore this email."
        ),
    )


def send_username_email(to_email: str, username: str) -> bool:
    """Send an account username recovery notice."""
    return _send_email(
        to_email=to_email,
        subject="Username Recovery - AtlasMind AI",
        body=(
            "Hello,\n\n"
            "We received a request to recover your AtlasMind AI username.\n\n"
            f"Your username is: {username}\n\n"
            "If you did not request this, please ignore this email."
        ),
    )


def send_otp_email(to_email: str, username: str, code: str, purpose: str = "Sign In") -> bool:
    """Send a 6-digit OTP verification code for passwordless login or email update."""
    return _send_email(
        to_email=to_email,
        subject=f"AtlasMind AI Verification OTP ({purpose})",
        body=(
            f"Hello {username},\n\n"
            f"Your 6-digit verification OTP for {purpose} is: {code}\n\n"
            "This code expires in 10 minutes. If you did not request this, please ignore this email."
        ),
    )
