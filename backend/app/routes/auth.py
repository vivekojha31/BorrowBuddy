from datetime import datetime, timedelta, timezone
import re
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import EmailStr, TypeAdapter, ValidationError
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import (
    ALLOWED_HOSTELS,
    AuthResponse,
    LoginRequest,
    OtpChallengeResponse,
    ResendOtpRequest,
    UserPublic,
    VerifyOtpRequest,
)
from app.services.cloudinary_service import delete_item_image, upload_profile_image
from app.services.email_service import is_smtp_configured, send_otp_email
from app.utils.security import (
    create_access_token,
    generate_otp_code,
    hash_otp,
    verify_otp_hash,
)
from app.utils.serializers import serialize_user

router = APIRouter(prefix="/auth", tags=["Authentication"])
_email_adapter = TypeAdapter(EmailStr)


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _validate_email(email: str) -> str:
    cleaned = email.strip().lower()
    try:
        return str(_email_adapter.validate_python(cleaned)).lower()
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter a valid email address.",
        ) from exc


def _validate_hostel_and_reg(hostel: str, registration_number: str) -> tuple[str, str]:
    clean_hostel = hostel.strip()
    if clean_hostel not in ALLOWED_HOSTELS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Hostel must be one of: {', '.join(ALLOWED_HOSTELS)}.",
        )

    clean_reg = registration_number.strip()
    if len(clean_reg) != 8 or not re.fullmatch(r"\d{8}", clean_reg):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Registration number must be exactly 8 numeric digits.",
        )
    return clean_hostel, clean_reg


def _issue_and_send_otp(db: Database, user_doc: dict, check_rate_limit: bool = True) -> None:
    """Generate, hash, rate-limit, store, and email a 6-digit verification OTP."""
    settings = get_settings()
    if not is_smtp_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email delivery is not configured on the server.",
        )

    now = datetime.now(timezone.utc)
    clean_email = user_doc["email"]
    existing_otp = db.email_otps.find_one({"email": clean_email})

    resend_count = 1
    window_start = now

    if check_rate_limit and existing_otp:
        last_sent = _as_utc(existing_otp.get("last_sent_at"))
        if last_sent:
            elapsed = (now - last_sent).total_seconds()
            if elapsed < settings.OTP_RESEND_COOLDOWN_SECONDS:
                wait_seconds = int(settings.OTP_RESEND_COOLDOWN_SECONDS - elapsed) + 1
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Please wait {wait_seconds} seconds before requesting another OTP.",
                    headers={"Retry-After": str(wait_seconds)},
                )

        prev_window_start = _as_utc(existing_otp.get("window_start_at")) or now
        if (now - prev_window_start) < timedelta(hours=1):
            prev_count = int(existing_otp.get("resend_count", 0))
            if prev_count >= settings.OTP_MAX_RESENDS_PER_HOUR:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many OTP requests. Please wait an hour before trying again.",
                )
            resend_count = prev_count + 1
            window_start = prev_window_start

    otp_code = generate_otp_code()
    otp_hash = hash_otp(str(user_doc["_id"]), otp_code)
    expires_at = now + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)

    db.email_otps.update_one(
        {"email": clean_email},
        {
            "$set": {
                "user_id": user_doc["_id"],
                "email": clean_email,
                "otp_hash": otp_hash,
                "expires_at": expires_at,
                "attempts": 0,
                "last_sent_at": now,
                "resend_count": resend_count,
                "window_start_at": window_start,
            }
        },
        upsert=True,
    )

    try:
        send_otp_email(
            clean_email,
            user_doc.get("name", "Student"),
            otp_code,
            settings.OTP_EXPIRE_MINUTES,
        )
    except Exception as exc:
        db.email_otps.delete_one({"email": clean_email})
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to send OTP verification email. Please check email configuration.",
        ) from exc


@router.post("/register", response_model=OtpChallengeResponse, status_code=status.HTTP_201_CREATED)
async def register(
    name: str = Form(...),
    email: str = Form(...),
    department: str = Form(...),
    hostel: str = Form(...),
    registration_number: str = Form(...),
    photo: UploadFile = File(...),
    db: Database = Depends(get_db),
):
    """Register a new unverified student account (passwordless) and send a 6-digit OTP email."""
    clean_name = name.strip()
    clean_dept = department.strip()
    if len(clean_name) < 2 or len(clean_name) > 80:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Full name must be between 2 and 80 characters.",
        )
    if len(clean_dept) < 2 or len(clean_dept) > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Department must be between 2 and 100 characters.",
        )

    clean_email = _validate_email(email)
    clean_hostel, clean_reg = _validate_hostel_and_reg(hostel, registration_number)

    settings = get_settings()
    allowed_domains = settings.allowed_domains_list
    if allowed_domains:
        email_domain = clean_email.split("@")[-1].lower()
        if not any(
            email_domain == domain or email_domain.endswith(f".{domain}")
            for domain in allowed_domains
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please register with an approved college email address.",
            )

    if db.users.find_one({"email": clean_email}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please log in instead.",
        )
    if db.users.find_one({"registration_number": clean_reg}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this registration number already exists.",
        )

    photo_url, photo_public_id = await upload_profile_image(photo)

    user_doc = {
        "name": clean_name,
        "email": clean_email,
        "department": clean_dept,
        "hostel": clean_hostel,
        "registration_number": clean_reg,
        "photo_url": photo_url,
        "photo_public_id": photo_public_id,
        "is_verified": False,
        "rating_avg": 0.0,
        "rating_count": 0,
        "created_at": datetime.now(timezone.utc),
    }

    try:
        result = db.users.insert_one(user_doc)
    except DuplicateKeyError as exc:
        delete_item_image(photo_public_id)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email or registration number already exists.",
        ) from exc

    user_doc["_id"] = result.inserted_id

    try:
        _issue_and_send_otp(db, user_doc, check_rate_limit=False)
    except HTTPException:
        db.users.delete_one({"_id": result.inserted_id})
        delete_item_image(photo_public_id)
        raise

    return OtpChallengeResponse(
        message=f"A 6-digit verification OTP has been sent to {clean_email}.",
        email=clean_email,
        requires_verification=True,
        resend_cooldown_seconds=settings.OTP_RESEND_COOLDOWN_SECONDS,
    )


@router.post("/login", response_model=OtpChallengeResponse)
def login(payload: LoginRequest, db: Database = Depends(get_db)):
    """Start passwordless sign-in by sending a 6-digit OTP to the registered email."""
    settings = get_settings()
    clean_email = _validate_email(str(payload.email))
    user_doc = db.users.find_one({"email": clean_email})
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No student account found with this email. Please sign up first.",
        )

    _issue_and_send_otp(db, user_doc, check_rate_limit=True)

    return OtpChallengeResponse(
        message=f"A 6-digit login OTP has been sent to {clean_email}.",
        email=clean_email,
        requires_verification=True,
        resend_cooldown_seconds=settings.OTP_RESEND_COOLDOWN_SECONDS,
    )


@router.post("/verify-otp", response_model=AuthResponse)
def verify_otp(payload: VerifyOtpRequest, db: Database = Depends(get_db)):
    """Verify the 6-digit OTP, mark account verified, and issue a JWT session."""
    settings = get_settings()
    clean_email = _validate_email(str(payload.email))
    user_doc = db.users.find_one({"email": clean_email})
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No student account found with this email.",
        )

    otp_doc = db.email_otps.find_one({"email": clean_email})
    if not otp_doc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active OTP found. Please click Resend OTP.",
        )

    now = datetime.now(timezone.utc)
    expires_at = _as_utc(otp_doc.get("expires_at"))
    if not expires_at or now > expires_at:
        db.email_otps.delete_one({"_id": otp_doc["_id"]})
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OTP has expired. Please click Resend OTP for a new code.",
        )

    attempts = int(otp_doc.get("attempts", 0))
    if attempts >= settings.OTP_MAX_ATTEMPTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many incorrect OTP attempts. Please request a new OTP.",
        )

    if not verify_otp_hash(str(user_doc["_id"]), payload.otp, otp_doc.get("otp_hash", "")):
        db.email_otps.update_one(
            {"_id": otp_doc["_id"]},
            {"$inc": {"attempts": 1}},
        )
        remaining = max(settings.OTP_MAX_ATTEMPTS - (attempts + 1), 0)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid OTP code. {remaining} attempt(s) remaining.",
        )

    db.users.update_one(
        {"_id": user_doc["_id"]},
        {"$set": {"is_verified": True, "verified_at": now}},
    )
    db.email_otps.delete_one({"_id": otp_doc["_id"]})

    updated_user = db.users.find_one({"_id": user_doc["_id"]})
    token = create_access_token(str(updated_user["_id"]))
    return AuthResponse(access_token=token, user=UserPublic(**serialize_user(updated_user)))


@router.post("/resend-otp", response_model=OtpChallengeResponse)
def resend_otp(payload: ResendOtpRequest, db: Database = Depends(get_db)):
    """Resend a fresh 6-digit OTP to a student's email with rate limiting."""
    settings = get_settings()
    clean_email = _validate_email(str(payload.email))
    user_doc = db.users.find_one({"email": clean_email})
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No student account found with this email.",
        )

    _issue_and_send_otp(db, user_doc, check_rate_limit=True)

    return OtpChallengeResponse(
        message=f"A new 6-digit OTP has been sent to {clean_email}.",
        email=clean_email,
        requires_verification=True,
        resend_cooldown_seconds=settings.OTP_RESEND_COOLDOWN_SECONDS,
    )


@router.get("/me", response_model=UserPublic)
def get_me(current_user: dict = Depends(get_current_user)):
    """Return the currently authenticated student's profile."""
    return UserPublic(**serialize_user(current_user))
