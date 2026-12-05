from pydantic import BaseModel, EmailStr, Field

ALLOWED_HOSTELS = [
    "BH1",
    "BH2",
    "BH3",
    "BH4",
    "BH5",
    "BH6",
    "BH7",
    "BH8",
    "GH1",
    "GH2",
    "GH3",
    "GH4",
    "GH5",
    "GH6",
    "Day Scholar",
]


class UserPublic(BaseModel):
    id: str
    name: str
    email: str
    department: str
    hostel: str = ""
    registration_number: str = ""
    photo_url: str = ""
    is_verified: bool = False
    rating_avg: float = 0.0
    rating_count: int = 0
    created_at: str | None = None


class RegisterResponse(BaseModel):
    message: str
    email: str
    requires_verification: bool = True
    resend_cooldown_seconds: int = 60


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=120)
    password: str = Field(..., min_length=1)


class VerifyOtpRequest(BaseModel):
    email: EmailStr
    otp: str = Field(..., pattern=r"^\d{6}$")


class ResendOtpRequest(BaseModel):
    email: EmailStr


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ForgotPasswordResponse(BaseModel):
    message: str
    email_sent: bool = False
    reset_link: str | None = None


class ResetPasswordRequest(BaseModel):
    reset_token: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=6, max_length=128)
