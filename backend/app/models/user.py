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
    rating_avg: float = 0.0
    rating_count: int = 0
    created_at: str | None = None


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class ForgotPasswordVerifyRequest(BaseModel):
    email: EmailStr
    hostel: str = Field(..., min_length=2, max_length=30)
    registration_number: str = Field(..., min_length=8, max_length=8)


class ForgotPasswordVerifyResponse(BaseModel):
    reset_token: str
    message: str


class ResetPasswordRequest(BaseModel):
    reset_token: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=6, max_length=128)
