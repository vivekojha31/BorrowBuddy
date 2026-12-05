from email.message import EmailMessage
import smtplib
import httpx

from app.config import get_settings


def is_smtp_configured() -> bool:
    """Return True when an email delivery provider (Webhook, Brevo, Resend, or SMTP) is configured."""
    settings = get_settings()
    has_webhook = bool(settings.EMAIL_WEBHOOK_URL.strip())
    has_brevo = bool(
        settings.BREVO_API_KEY.strip()
        and (
            settings.EMAIL_FROM.strip()
            or settings.SMTP_FROM.strip()
            or settings.SMTP_USER.strip()
        )
    )
    has_resend = bool(settings.RESEND_API_KEY.strip())
    has_smtp = bool(
        settings.SMTP_HOST.strip()
        and settings.SMTP_USER.strip()
        and settings.SMTP_PASSWORD.strip()
    )
    return has_webhook or has_brevo or has_resend or has_smtp


def _sender_email() -> str:
    settings = get_settings()
    return (
        settings.EMAIL_FROM.strip()
        or settings.SMTP_FROM.strip()
        or settings.SMTP_USER.strip()
    )


def _send_via_webhook(
    to_email: str,
    student_name: str,
    subject: str,
    text_body: str,
    html_body: str,
) -> None:
    """Send email over HTTPS via Google Apps Script or custom webhook."""
    settings = get_settings()
    payload: dict = {
        "to": to_email,
        "name": student_name,
        "subject": subject,
        "text": text_body,
        "html": html_body,
    }
    if settings.EMAIL_WEBHOOK_SECRET.strip():
        payload["secret"] = settings.EMAIL_WEBHOOK_SECRET.strip()

    resp = httpx.post(
        settings.EMAIL_WEBHOOK_URL.strip(),
        json=payload,
        follow_redirects=True,
        timeout=15.0,
    )
    resp.raise_for_status()
    content_type = resp.headers.get("content-type", "")
    if "application/json" in content_type:
        data = resp.json()
        if isinstance(data, dict) and data.get("ok") is False:
            raise RuntimeError(data.get("error") or "Webhook failed to send email.")


def _send_via_brevo(
    to_email: str,
    student_name: str,
    subject: str,
    text_body: str,
    html_body: str,
) -> None:
    settings = get_settings()
    sender_email = _sender_email()
    if not sender_email:
        raise RuntimeError("EMAIL_FROM (or SMTP_USER) must be set when using BREVO_API_KEY.")

    resp = httpx.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.BREVO_API_KEY.strip(),
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        json={
            "sender": {"name": "BorrowBuddy", "email": sender_email},
            "to": [{"email": to_email, "name": student_name}],
            "subject": subject,
            "textContent": text_body,
            "htmlContent": html_body,
        },
        timeout=15.0,
    )
    resp.raise_for_status()


def _send_via_resend(to_email: str, subject: str, text_body: str, html_body: str) -> None:
    settings = get_settings()
    sender_email = _sender_email() or "onboarding@resend.dev"
    from_header = sender_email if "<" in sender_email else f"BorrowBuddy <{sender_email}>"

    resp = httpx.post(
        "https://api.resend.com/emails",
        headers={
            "Authorization": f"Bearer {settings.RESEND_API_KEY.strip()}",
            "Content-Type": "application/json",
        },
        json={
            "from": from_header,
            "to": [to_email],
            "subject": subject,
            "text": text_body,
            "html": html_body,
        },
        timeout=15.0,
    )
    resp.raise_for_status()


def _send_via_smtp(to_email: str, subject: str, text_body: str, html_body: str) -> None:
    settings = get_settings()
    sender = _sender_email()

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"BorrowBuddy <{sender}>"
    msg["To"] = to_email
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    if settings.SMTP_PORT == 465:
        with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=8) as server:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
    else:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=8) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)


def _dispatch_email(
    to_email: str,
    student_name: str,
    subject: str,
    text_body: str,
    html_body: str,
) -> None:
    settings = get_settings()
    if settings.EMAIL_WEBHOOK_URL.strip():
        _send_via_webhook(to_email, student_name, subject, text_body, html_body)
    elif settings.BREVO_API_KEY.strip():
        _send_via_brevo(to_email, student_name, subject, text_body, html_body)
    elif settings.RESEND_API_KEY.strip():
        _send_via_resend(to_email, subject, text_body, html_body)
    else:
        _send_via_smtp(to_email, subject, text_body, html_body)


def send_otp_email(
    to_email: str,
    student_name: str,
    otp_code: str,
    expire_minutes: int = 5,
) -> None:
    """Send a 6-digit email verification OTP."""
    subject = "BorrowBuddy — Your Verification OTP"
    text_body = (
        f"Hi {student_name},\n\n"
        f"Your BorrowBuddy OTP code is: {otp_code}\n\n"
        f"This code expires in {expire_minutes} minutes.\n"
        f"If you did not request this code, please ignore this email.\n"
    )
    html_body = f"""
        <div style="font-family: Arial, sans-serif; max-width: 520px; margin: 0 auto; color: #1e293b;">
          <h2 style="color: #4f46e5;">Your BorrowBuddy OTP Code</h2>
          <p>Hi {student_name},</p>
          <p>Enter the 6-digit code below to verify your email and sign in to BorrowBuddy:</p>
          <div style="margin: 24px 0; padding: 16px; background-color: #eef2ff; border-radius: 10px; text-align: center;">
            <span style="font-size: 32px; font-weight: 700; letter-spacing: 8px; color: #3730a3;">
              {otp_code}
            </span>
          </div>
          <p style="font-size: 13px; color: #475569;">
            This OTP expires in <strong>{expire_minutes} minutes</strong>. Never share it with anyone.
          </p>
          <p style="font-size: 12px; color: #94a3b8;">
            If you did not request this, you can safely ignore this email.
          </p>
        </div>
    """
    _dispatch_email(to_email, student_name, subject, text_body, html_body)


def send_password_reset_email(to_email: str, student_name: str, reset_link: str) -> None:
    """Send a password reset link email."""
    subject = "BorrowBuddy — Reset Your Password"
    text_body = (
        f"Hi {student_name},\n\n"
        f"We received a request to reset your BorrowBuddy password.\n"
        f"Click the link below to set a new password (valid for 15 minutes):\n\n"
        f"{reset_link}\n\n"
        f"If you did not request this, you can safely ignore this email.\n"
    )
    html_body = f"""
        <div style="font-family: Arial, sans-serif; max-width: 520px; margin: 0 auto; color: #1e293b;">
          <h2 style="color: #4f46e5;">Reset your BorrowBuddy password</h2>
          <p>Hi {student_name},</p>
          <p>Click the button below to choose a new password. This link expires in 15 minutes.</p>
          <p style="margin: 24px 0;">
            <a href="{reset_link}"
               style="background-color: #4f46e5; color: #ffffff; padding: 12px 20px;
                      text-decoration: none; border-radius: 8px; font-weight: 600;">
              Reset Password
            </a>
          </p>
          <p style="font-size: 12px; color: #64748b;">
            Or copy and paste this link into your browser:<br />
            <a href="{reset_link}">{reset_link}</a>
          </p>
          <p style="font-size: 12px; color: #94a3b8;">
            If you did not request a password reset, you can safely ignore this email.
          </p>
        </div>
    """
    _dispatch_email(to_email, student_name, subject, text_body, html_body)
