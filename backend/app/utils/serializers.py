from datetime import datetime
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException, status


def parse_object_id(id_str: str, field_name: str = "ID") -> ObjectId:
    """Convert a hex string into a BSON ObjectId or raise 400."""
    try:
        return ObjectId(id_str)
    except (InvalidId, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid {field_name} format.",
        ) from exc


def _iso(val: datetime | str | None) -> str | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.isoformat()
    return str(val)


def serialize_user_summary(doc: dict | None) -> dict | None:
    """Serialize minimal public owner/borrower details."""
    if not doc:
        return None
    return {
        "id": str(doc["_id"]),
        "name": doc.get("name", ""),
        "email": doc.get("email", ""),
        "department": doc.get("department", ""),
        "hostel": doc.get("hostel", ""),
        "registration_number": doc.get("registration_number", ""),
        "photo_url": doc.get("photo_url", ""),
        "is_verified": bool(doc.get("is_verified", False)),
        "rating_avg": round(float(doc.get("rating_avg", 0.0)), 2),
        "rating_count": int(doc.get("rating_count", 0)),
    }


def serialize_user(doc: dict) -> dict:
    """Serialize a full user document without password_hash."""
    return {
        "id": str(doc["_id"]),
        "name": doc.get("name", ""),
        "email": doc.get("email", ""),
        "department": doc.get("department", ""),
        "hostel": doc.get("hostel", ""),
        "registration_number": doc.get("registration_number", ""),
        "photo_url": doc.get("photo_url", ""),
        "is_verified": bool(doc.get("is_verified", False)),
        "rating_avg": round(float(doc.get("rating_avg", 0.0)), 2),
        "rating_count": int(doc.get("rating_count", 0)),
        "created_at": _iso(doc.get("created_at")),
    }


def serialize_item(doc: dict, owner_doc: dict | None = None) -> dict:
    """Serialize an item document with optional embedded owner summary."""
    return {
        "id": str(doc["_id"]),
        "owner_id": str(doc["owner_id"]),
        "name": doc.get("name", ""),
        "description": doc.get("description", ""),
        "category": doc.get("category", ""),
        "condition": doc.get("condition", ""),
        "image_url": doc.get("image_url", ""),
        "is_available": bool(doc.get("is_available", True)),
        "owner": serialize_user_summary(owner_doc),
        "created_at": _iso(doc.get("created_at")),
        "updated_at": _iso(doc.get("updated_at")),
    }


def serialize_request(
    doc: dict,
    item_doc: dict | None = None,
    owner_doc: dict | None = None,
    borrower_doc: dict | None = None,
    has_reviewed: bool = False,
) -> dict:
    """Serialize a borrow request with item, owner, and borrower summaries."""
    item_summary = None
    if item_doc:
        item_summary = {
            "id": str(item_doc["_id"]),
            "name": item_doc.get("name", ""),
            "category": item_doc.get("category", ""),
            "condition": item_doc.get("condition", ""),
            "image_url": item_doc.get("image_url", ""),
            "is_available": bool(item_doc.get("is_available", True)),
        }

    return {
        "id": str(doc["_id"]),
        "item_id": str(doc["item_id"]),
        "owner_id": str(doc["owner_id"]),
        "borrower_id": str(doc["borrower_id"]),
        "start_date": doc.get("start_date", ""),
        "end_date": doc.get("end_date", ""),
        "status": doc.get("status", "pending"),
        "note": doc.get("note", ""),
        "returned_at": _iso(doc.get("returned_at")),
        "created_at": _iso(doc.get("created_at")),
        "updated_at": _iso(doc.get("updated_at")),
        "item": item_summary,
        "owner": serialize_user_summary(owner_doc),
        "borrower": serialize_user_summary(borrower_doc),
        "has_reviewed": has_reviewed,
    }


def serialize_review(
    doc: dict,
    reviewer_doc: dict | None = None,
    item_name: str | None = None,
) -> dict:
    """Serialize a review document."""
    return {
        "id": str(doc["_id"]),
        "request_id": str(doc["request_id"]),
        "reviewer_id": str(doc["reviewer_id"]),
        "reviewee_id": str(doc["reviewee_id"]),
        "rating": int(doc.get("rating", 0)),
        "comment": doc.get("comment", ""),
        "reviewer": serialize_user_summary(reviewer_doc),
        "item_name": item_name,
        "created_at": _iso(doc.get("created_at")),
    }
