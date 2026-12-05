from email.message import EmailMessage
import smtplib

from app.config import get_settings


def is_smtp_configured() -> bool:
    """Return True when SMTP settings are configured for sending emails."""
    settings = get_settings()
    return bool(settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD)


def _send_email_message(msg: EmailMessage) -> None:
    settings = get_settings()
    if settings.SMTP_PORT == 465:
        with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
    else:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)


def send_otp_email(
    to_email: str,
    student_name: str,
    otp_code: str,
    expire_minutes: int = 5,
) -> None:
    """Send a 6-digit email verification OTP via SMTP."""
    settings = get_settings()
    sender = settings.SMTP_FROM.strip() or settings.SMTP_USER

    msg = EmailMessage()
    msg["Subject"] = "BorrowBuddy — Verify Your Email (OTP)"
    msg["From"] = f"BorrowBuddy <{sender}>"
    msg["To"] = to_email

    msg.set_content(
        f"Hi {student_name},\n\n"
        f"Your BorrowBuddy verification OTP is: {otp_code}\n\n"
        f"This code expires in {expire_minutes} minutes.\n"
        f"If you did not create a BorrowBuddy account, please ignore this email.\n"
    )
    msg.add_alternative(
        f"""
        <div style="font-family: Arial, sans-serif; max-width: 520px; margin: 0 auto; color: #1e293b;">
          <h2 style="color: #4f46e5;">Verify your BorrowBuddy email</h2>
          <p>Hi {student_name},</p>
          <p>Use the 6-digit verification code below to activate your student account:</p>
          <div style="margin: 24px 0; padding: 16px; background-color: #eef2ff; border-radius: 10px; text-align: center;">
            <span style="font-size: 32px; font-weight: 700; letter-spacing: 8px; color: #3730a3;">
              {otp_code}
            </span>
          </div>
          <p style="font-size: 13px; color: #475569;">
            This OTP expires in <strong>{expire_minutes} minutes</strong>. Never share it with anyone.
          </p>
          <p style="font-size: 12px; color: #94a3b8;">
            If you did not register on BorrowBuddy, you can safely ignore this email.
          </p>
        </div>
        """,
        subtype="html",
    )

    _send_email_message(msg)


def send_password_reset_email(to_email: str, student_name: str, reset_link: str) -> None:
    """Send a password reset link email via SMTP."""
    settings = get_settings()
    sender = settings.SMTP_FROM.strip() or settings.SMTP_USER

    msg = EmailMessage()
    msg["Subject"] = "BorrowBuddy — Reset Your Password"
    msg["From"] = f"BorrowBuddy <{sender}>"
    msg["To"] = to_email

    msg.set_content(
        f"Hi {student_name},\n\n"
        f"We received a request to reset your BorrowBuddy password.\n"
        f"Click the link below to set a new password (valid for 15 minutes):\n\n"
        f"{reset_link}\n\n"
        f"If you did not request this, you can safely ignore this email.\n"
    )
    msg.add_alternative(
        f"""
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
        """,
        subtype="html",
    )

    _send_email_message(msg)
