from datetime import datetime, timezone
import re
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import EmailStr, TypeAdapter, ValidationError
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

import jwt
from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import (
    ALLOWED_HOSTELS,
    AuthResponse,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    ResetPasswordRequest,
    UserPublic,
)
from app.services.cloudinary_service import delete_item_image, upload_profile_image
from app.services.email_service import is_smtp_configured, send_password_reset_email
from app.utils.security import (
    create_access_token,
    create_password_reset_token,
    hash_password,
    verify_password,
    verify_password_reset_token,
)
from app.utils.serializers import parse_object_id, serialize_user

router = APIRouter(prefix="/auth", tags=["Authentication"])
_email_adapter = TypeAdapter(EmailStr)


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


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    department: str = Form(...),
    hostel: str = Form(...),
    registration_number: str = Form(...),
    photo: UploadFile = File(...),
    db: Database = Depends(get_db),
):
    """Register a new student account with hostel, 8-char registration number, and photograph."""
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
    if len(password) < 6 or len(password) > 128:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be between 6 and 128 characters.",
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
            detail="An account with this email already exists.",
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
        "password_hash": hash_password(password),
        "department": clean_dept,
        "hostel": clean_hostel,
        "registration_number": clean_reg,
        "photo_url": photo_url,
        "photo_public_id": photo_public_id,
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
    token = create_access_token(str(result.inserted_id))
    return AuthResponse(access_token=token, user=UserPublic(**serialize_user(user_doc)))


@router.post("/login", response_model=AuthResponse)
async def login(
    email: str = Form(...),
    password: str = Form(...),
    hostel: str = Form(...),
    registration_number: str = Form(...),
    photo: UploadFile | None = File(default=None),
    db: Database = Depends(get_db),
):
    """Authenticate a student and verify/update hostel, 8-char registration number, and photograph."""
    clean_email = _validate_email(email)
    clean_hostel, clean_reg = _validate_hostel_and_reg(hostel, registration_number)

    user_doc = db.users.find_one({"email": clean_email})
    if not user_doc or not verify_password(password, user_doc.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    existing_reg = user_doc.get("registration_number", "")
    if existing_reg and existing_reg != clean_reg:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Registration number does not match this student account.",
        )

    if not existing_reg:
        conflict = db.users.find_one(
            {"registration_number": clean_reg, "_id": {"$ne": user_doc["_id"]}}
        )
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This registration number is already linked to another account.",
            )

    updates: dict = {
        "hostel": clean_hostel,
        "registration_number": clean_reg,
    }

    if photo is not None and photo.filename:
        old_public_id = user_doc.get("photo_public_id")
        new_photo_url, new_photo_public_id = await upload_profile_image(photo)
        updates["photo_url"] = new_photo_url
        updates["photo_public_id"] = new_photo_public_id
        if old_public_id:
            delete_item_image(old_public_id)
    elif not user_doc.get("photo_url"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload your student photograph.",
        )

    db.users.update_one({"_id": user_doc["_id"]}, {"$set": updates})
    updated_user = db.users.find_one({"_id": user_doc["_id"]})

    token = create_access_token(str(updated_user["_id"]))
    return AuthResponse(access_token=token, user=UserPublic(**serialize_user(updated_user)))


@router.get("/me", response_model=UserPublic)
def get_me(current_user: dict = Depends(get_current_user)):
    """Return the currently authenticated student's profile."""
    return UserPublic(**serialize_user(current_user))


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    db: Database = Depends(get_db),
):
    """Send a password reset link to the student's registered email address."""
    clean_email = _validate_email(str(payload.email))
    user_doc = db.users.find_one({"email": clean_email})
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No student account found with this email address. Please sign up first.",
        )

    settings = get_settings()
    reset_token = create_password_reset_token(str(user_doc["_id"]))
    reset_link = f"{settings.frontend_base_url}/reset-password?token={reset_token}"

    if is_smtp_configured():
        try:
            send_password_reset_email(clean_email, user_doc.get("name", "Student"), reset_link)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to send password reset email. Please check SMTP configuration.",
            ) from exc
        return ForgotPasswordResponse(
            message=f"Password reset link has been sent to {clean_email}.",
            email_sent=True,
        )

    return ForgotPasswordResponse(
        message="SMTP email is not configured on the server yet. Open the reset link below to reset your password:",
        email_sent=False,
        reset_link=reset_link,
    )


@router.post("/reset-password")
def reset_password(
    payload: ResetPasswordRequest,
    db: Database = Depends(get_db),
):
    """Reset a student's password using a valid short-lived reset token."""
    try:
        user_id = verify_password_reset_token(payload.reset_token)
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Reset session expired. Please verify your details again.",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid password reset token.",
        ) from exc

    obj_id = parse_object_id(user_id, "user ID")
    result = db.users.update_one(
        {"_id": obj_id},
        {"$set": {"password_hash": hash_password(payload.new_password)}},
    )
    if result.matched_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student account not found.",
        )

    return {"message": "Password reset successful. You can now log in with your new password."}
