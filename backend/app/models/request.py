from datetime import date
from pydantic import BaseModel, Field, field_validator


class CreateBorrowRequest(BaseModel):
    item_id: str = Field(..., min_length=1)
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    note: str = Field(default="", max_length=500)

    @field_validator("note")
    @classmethod
    def clean_note(cls, value: str) -> str:
        return value.strip()

    @field_validator("start_date", "end_date")
    @classmethod
    def valid_iso_date(cls, value: str) -> str:
        date.fromisoformat(value)
        return value


class BorrowRequestResponse(BaseModel):
    id: str
    item_id: str
    owner_id: str
    borrower_id: str
    start_date: str
    end_date: str
    status: str
    note: str = ""
    returned_at: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    item: dict | None = None
    owner: dict | None = None
    borrower: dict | None = None
    has_reviewed: bool = False


class DashboardResponse(BaseModel):
    listed_items: list[dict]
    received_requests: list[BorrowRequestResponse]
    sent_requests: list[BorrowRequestResponse]
    current_borrowed: list[BorrowRequestResponse]
    borrowing_history: list[BorrowRequestResponse]
