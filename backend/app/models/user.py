from pydantic import BaseModel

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
