"""Email tool that can send a real email via SMTP.

This tool is used by the email agents. It reads SMTP settings from
environment variables so you can plug in Gmail or any SMTP provider:

- SMTP_HOST
- SMTP_PORT
- SMTP_USER
- SMTP_PASSWORD
- SMTP_USE_TLS (optional, "true"/"false", default true)
"""

import os
import smtplib
from email.message import EmailMessage

from agents import function_tool


def _get_smtp_client() -> smtplib.SMTP:
    """Create and return an SMTP client using environment variables."""
    host = os.getenv("SMTP_HOST")
    port_str = os.getenv("SMTP_PORT")
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    use_tls = os.getenv("SMTP_USE_TLS", "true").lower() != "false"

    if not host or not port_str:
        raise RuntimeError(
            "SMTP_HOST and SMTP_PORT must be set in the environment to send emails."
        )

    port = int(port_str)
    client = smtplib.SMTP(host, port, timeout=30)

    if use_tls:
        client.starttls()

    if user and password:
        client.login(user, password)

    return client


@function_tool
def send_email(to: str, subject: str, body: str) -> str:
    """
    Send an email using SMTP and return a confirmation summary.

    The actual delivery depends on correct SMTP_* environment variables.
    """
    try:
        msg = EmailMessage()
        msg["From"] = os.getenv("SMTP_FROM", os.getenv("SMTP_USER", "no-reply@example.com"))
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(body)

        client = _get_smtp_client()
        try:
            client.send_message(msg)
        finally:
            client.quit()

        return f"Email sent to {to} with subject '{subject}'."
    except Exception as exc:
        return f"Failed to send email to {to}: {exc}"

