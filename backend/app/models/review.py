from pydantic import BaseModel, Field, field_validator


class CreateReviewRequest(BaseModel):
    request_id: str = Field(..., min_length=1)
    rating: int = Field(..., ge=1, le=5)
    comment: str = Field(default="", max_length=500)

    @field_validator("comment")
    @classmethod
    def clean_comment(cls, value: str) -> str:
        return value.strip()


class ReviewResponse(BaseModel):
    id: str
    request_id: str
    reviewer_id: str
    reviewee_id: str
    rating: int
    comment: str
    reviewer: dict | None = None
    item_name: str | None = None
    created_at: str | None = None


class UserProfileResponse(BaseModel):
    user: dict
    reviews: list[ReviewResponse]
    transactions: list[dict]
