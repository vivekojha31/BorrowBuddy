from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
import bcrypt
import jwt

from app.config import get_settings


def hash_password(password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against a stored bcrypt hash."""
    if not hashed_password:
        return False
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def generate_otp_code() -> str:
    """Generate a cryptographically random 6-digit numeric OTP."""
    return f"{secrets.randbelow(1_000_000):06d}"


def _otp_hmac_key() -> bytes:
    settings = get_settings()
    secret = settings.OTP_SECRET_KEY.strip() or settings.JWT_SECRET_KEY
    return secret.encode("utf-8")


def hash_otp(user_id: str, otp_code: str) -> str:
    """Hash a 6-digit OTP using HMAC-SHA256 bound to the user ID and server OTP secret."""
    message = f"{user_id}:{otp_code}".encode("utf-8")
    return hmac.new(_otp_hmac_key(), message, hashlib.sha256).hexdigest()


def verify_otp_hash(user_id: str, otp_code: str, expected_hash: str) -> bool:
    """Verify an OTP in constant time against its stored hash."""
    if not expected_hash:
        return False
    computed = hash_otp(user_id, otp_code)
    return hmac.compare_digest(computed, expected_hash)


def create_access_token(user_id: str, extra_claims: dict | None = None) -> str:
    """Create a signed JWT access token."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": user_id,
        "iat": now,
        "exp": expire,
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT access token."""
    settings = get_settings()
    return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])


def create_password_reset_token(user_id: str) -> str:
    """Create a short-lived (15 minute) JWT specifically scoped for password reset."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "purpose": "password_reset",
        "iat": now,
        "exp": now + timedelta(minutes=15),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def verify_password_reset_token(token: str) -> str:
    """Validate a password reset JWT and return the user_id subject."""
    payload = decode_access_token(token)
    if payload.get("purpose") != "password_reset" or not payload.get("sub"):
        raise jwt.InvalidTokenError("Invalid password reset token.")
    return str(payload["sub"])
