from pydantic import BaseModel

ALLOWED_CATEGORIES = [
    "Electronics",
    "Books & Notes",
    "Lab Equipment",
    "Sports & Fitness",
    "Musical Instruments",
    "Tools & Hardware",
    "Other",
]

ALLOWED_CONDITIONS = ["New", "Like New", "Good", "Fair"]


class BookedDateRange(BaseModel):
    start_date: str
    end_date: str


class ItemResponse(BaseModel):
    id: str
    owner_id: str
    name: str
    description: str
    category: str
    condition: str
    image_url: str
    is_available: bool
    owner: dict | None = None
    created_at: str | None = None
    updated_at: str | None = None


class ItemDetailResponse(ItemResponse):
    booked_ranges: list[BookedDateRange] = []
