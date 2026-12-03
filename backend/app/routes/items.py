import re
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pymongo import DESCENDING
from pymongo.database import Database

from app.database import get_db
from app.dependencies import get_current_user
from app.models.item import (
    ALLOWED_CATEGORIES,
    ALLOWED_CONDITIONS,
    ItemDetailResponse,
    ItemResponse,
)
from app.services.cloudinary_service import delete_item_image, upload_item_image
from app.utils.serializers import parse_object_id, serialize_item

router = APIRouter(prefix="/items", tags=["Items"])


def _validate_item_fields(name: str, description: str, category: str, condition: str) -> tuple[str, str, str, str]:
    clean_name = name.strip()
    clean_desc = description.strip()
    clean_cat = category.strip()
    clean_cond = condition.strip()

    if len(clean_name) < 2 or len(clean_name) > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Item name must be between 2 and 100 characters.",
        )
    if len(clean_desc) < 10 or len(clean_desc) > 1500:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Item description must be between 10 and 1500 characters.",
        )
    if clean_cat not in ALLOWED_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category must be one of: {', '.join(ALLOWED_CATEGORIES)}.",
        )
    if clean_cond not in ALLOWED_CONDITIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Condition must be one of: {', '.join(ALLOWED_CONDITIONS)}.",
        )
    return clean_name, clean_desc, clean_cat, clean_cond


@router.get("", response_model=list[ItemResponse])
def list_items(
    search: str | None = Query(default=None, max_length=100),
    category: str | None = Query(default=None, max_length=60),
    available_only: bool = Query(default=True),
    owner_id: str | None = Query(default=None),
    db: Database = Depends(get_db),
):
    """Browse listed items with optional name search, category filter, and availability filter."""
    query: dict = {}
    if available_only:
        query["is_available"] = True
    if category and category != "All":
        query["category"] = category
    if owner_id:
        query["owner_id"] = parse_object_id(owner_id, "owner ID")
    if search and search.strip():
        pattern = re.escape(search.strip())
        query["name"] = {"$regex": pattern, "$options": "i"}

    item_docs = list(db.items.find(query).sort("created_at", DESCENDING))
    if not item_docs:
        return []

    owner_ids = list({doc["owner_id"] for doc in item_docs})
    owners_map = {
        user["_id"]: user
        for user in db.users.find({"_id": {"$in": owner_ids}})
    }

    return [
        ItemResponse(**serialize_item(doc, owners_map.get(doc["owner_id"])))
        for doc in item_docs
    ]


@router.get("/{item_id}", response_model=ItemDetailResponse)
def get_item_detail(item_id: str, db: Database = Depends(get_db)):
    """Get complete details for a single item, its owner, and approved booked date ranges."""
    obj_id = parse_object_id(item_id, "item ID")
    item_doc = db.items.find_one({"_id": obj_id})
    if not item_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item not found.",
        )

    owner_doc = db.users.find_one({"_id": item_doc["owner_id"]})
    approved_requests = list(
        db.borrow_requests.find(
            {"item_id": obj_id, "status": "approved"},
            {"start_date": 1, "end_date": 1},
        ).sort("start_date", 1)
    )
    booked_ranges = [
        {"start_date": req["start_date"], "end_date": req["end_date"]}
        for req in approved_requests
    ]

    data = serialize_item(item_doc, owner_doc)
    data["booked_ranges"] = booked_ranges
    return ItemDetailResponse(**data)


@router.post("", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
async def create_item(
    name: str = Form(...),
    description: str = Form(...),
    category: str = Form(...),
    condition: str = Form(...),
    is_available: bool = Form(True),
    image: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Create a new item listing with an uploaded Cloudinary image."""
    clean_name, clean_desc, clean_cat, clean_cond = _validate_item_fields(
        name, description, category, condition
    )
    image_url, image_public_id = await upload_item_image(image)

    now = datetime.now(timezone.utc)
    item_doc = {
        "owner_id": current_user["_id"],
        "name": clean_name,
        "description": clean_desc,
        "category": clean_cat,
        "condition": clean_cond,
        "image_url": image_url,
        "image_public_id": image_public_id,
        "is_available": bool(is_available),
        "created_at": now,
        "updated_at": now,
    }
    result = db.items.insert_one(item_doc)
    item_doc["_id"] = result.inserted_id

    return ItemResponse(**serialize_item(item_doc, current_user))


@router.patch("/{item_id}", response_model=ItemResponse)
async def update_item(
    item_id: str,
    name: str | None = Form(default=None),
    description: str | None = Form(default=None),
    category: str | None = Form(default=None),
    condition: str | None = Form(default=None),
    is_available: bool | None = Form(default=None),
    image: UploadFile | None = File(default=None),
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Update an existing item listing (owner only)."""
    obj_id = parse_object_id(item_id, "item ID")
    item_doc = db.items.find_one({"_id": obj_id})
    if not item_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found.")

    if item_doc["owner_id"] != current_user["_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the item owner can update this listing.",
        )

    next_name = name if name is not None else item_doc["name"]
    next_desc = description if description is not None else item_doc["description"]
    next_cat = category if category is not None else item_doc["category"]
    next_cond = condition if condition is not None else item_doc["condition"]
    clean_name, clean_desc, clean_cat, clean_cond = _validate_item_fields(
        next_name, next_desc, next_cat, next_cond
    )

    updates: dict = {
        "name": clean_name,
        "description": clean_desc,
        "category": clean_cat,
        "condition": clean_cond,
        "updated_at": datetime.now(timezone.utc),
    }
    if is_available is not None:
        updates["is_available"] = bool(is_available)

    old_public_id = item_doc.get("image_public_id")
    if image is not None and image.filename:
        new_url, new_public_id = await upload_item_image(image)
        updates["image_url"] = new_url
        updates["image_public_id"] = new_public_id
        if old_public_id:
            delete_item_image(old_public_id)

    db.items.update_one({"_id": obj_id}, {"$set": updates})
    updated_doc = db.items.find_one({"_id": obj_id})
    return ItemResponse(**serialize_item(updated_doc, current_user))


@router.delete("/{item_id}", status_code=status.HTTP_200_OK)
def delete_item(
    item_id: str,
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Delete an item listing if it has no active approved borrowings (owner only)."""
    obj_id = parse_object_id(item_id, "item ID")
    item_doc = db.items.find_one({"_id": obj_id})
    if not item_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found.")

    if item_doc["owner_id"] != current_user["_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the item owner can delete this listing.",
        )

    active_borrow = db.borrow_requests.find_one(
        {"item_id": obj_id, "status": "approved"}
    )
    if active_borrow:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete an item while it has an active approved borrowing request.",
        )

    # Reject any remaining pending requests for this deleted item
    db.borrow_requests.update_many(
        {"item_id": obj_id, "status": "pending"},
        {
            "$set": {
                "status": "rejected",
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )
    delete_item_image(item_doc.get("image_public_id"))
    db.items.delete_one({"_id": obj_id})

    return {"message": "Item deleted successfully."}
