from datetime import date, datetime, timezone
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.database import Database

from app.utils.serializers import serialize_request


def validate_borrow_dates(start_str: str, end_str: str) -> None:
    """Validate that start_date is not in the past and end_date >= start_date."""
    start = date.fromisoformat(start_str)
    end = date.fromisoformat(end_str)
    today = datetime.now(timezone.utc).date()

    if start < today:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Borrowing start date cannot be in the past.",
        )
    if end < start:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Return date must be on or after the start date.",
        )


def find_overlapping_approved_booking(
    db: Database,
    item_id: ObjectId,
    start_date: str,
    end_date: str,
    exclude_request_id: ObjectId | None = None,
) -> dict | None:
    """Return an existing approved booking whose date range overlaps [start_date, end_date]."""
    query: dict = {
        "item_id": item_id,
        "status": "approved",
        "start_date": {"$lte": end_date},
        "end_date": {"$gte": start_date},
    }
    if exclude_request_id is not None:
        query["_id"] = {"$ne": exclude_request_id}
    return db.borrow_requests.find_one(query)


def hydrate_requests(
    db: Database,
    request_docs: list[dict],
    viewer_id: ObjectId | None = None,
) -> list[dict]:
    """Batch-load referenced items, owners, borrowers, and review status for requests."""
    if not request_docs:
        return []

    item_ids = list({doc["item_id"] for doc in request_docs})
    user_ids = list(
        {doc["owner_id"] for doc in request_docs}
        | {doc["borrower_id"] for doc in request_docs}
    )

    items_map = {
        item["_id"]: item for item in db.items.find({"_id": {"$in": item_ids}})
    }
    users_map = {
        user["_id"]: user for user in db.users.find({"_id": {"$in": user_ids}})
    }

    reviewed_request_ids: set[ObjectId] = set()
    if viewer_id is not None:
        req_ids = [doc["_id"] for doc in request_docs]
        reviewed_docs = db.reviews.find(
            {"request_id": {"$in": req_ids}, "reviewer_id": viewer_id},
            {"request_id": 1},
        )
        reviewed_request_ids = {r["request_id"] for r in reviewed_docs}

    return [
        serialize_request(
            doc,
            item_doc=items_map.get(doc["item_id"]),
            owner_doc=users_map.get(doc["owner_id"]),
            borrower_doc=users_map.get(doc["borrower_id"]),
            has_reviewed=doc["_id"] in reviewed_request_ids,
        )
        for doc in request_docs
    ]
