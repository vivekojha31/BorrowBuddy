from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import DESCENDING
from pymongo.database import Database

from app.database import get_db
from app.dependencies import get_current_user
from app.models.request import (
    BorrowRequestResponse,
    CreateBorrowRequest,
    DashboardResponse,
)
from app.services.request_service import (
    find_overlapping_approved_booking,
    hydrate_requests,
    validate_borrow_dates,
)
from app.utils.serializers import parse_object_id, serialize_item

router = APIRouter(prefix="/requests", tags=["Borrowing Requests"])


@router.post("", response_model=BorrowRequestResponse, status_code=status.HTTP_201_CREATED)
def create_borrow_request(
    payload: CreateBorrowRequest,
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Submit a borrowing request for an available item."""
    validate_borrow_dates(payload.start_date, payload.end_date)

    item_obj_id = parse_object_id(payload.item_id, "item ID")
    item_doc = db.items.find_one({"_id": item_obj_id})
    if not item_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found.")

    if item_doc["owner_id"] == current_user["_id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot request to borrow your own item.",
        )

    if not item_doc.get("is_available", True):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This item is currently marked as unavailable by the owner.",
        )

    overlap = find_overlapping_approved_booking(
        db, item_obj_id, payload.start_date, payload.end_date
    )
    if overlap:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"This item is already booked from {overlap['start_date']} to {overlap['end_date']}. "
                "Please select non-overlapping dates."
            ),
        )

    duplicate_pending = db.borrow_requests.find_one(
        {
            "item_id": item_obj_id,
            "borrower_id": current_user["_id"],
            "status": "pending",
            "start_date": {"$lte": payload.end_date},
            "end_date": {"$gte": payload.start_date},
        }
    )
    if duplicate_pending:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already have a pending request for this item covering these dates.",
        )

    now = datetime.now(timezone.utc)
    req_doc = {
        "item_id": item_obj_id,
        "owner_id": item_doc["owner_id"],
        "borrower_id": current_user["_id"],
        "start_date": payload.start_date,
        "end_date": payload.end_date,
        "status": "pending",
        "note": payload.note,
        "returned_at": None,
        "created_at": now,
        "updated_at": now,
    }
    result = db.borrow_requests.insert_one(req_doc)
    req_doc["_id"] = result.inserted_id

    hydrated = hydrate_requests(db, [req_doc], viewer_id=current_user["_id"])[0]
    return BorrowRequestResponse(**hydrated)


@router.get("/received", response_model=list[BorrowRequestResponse])
def get_received_requests(
    status_filter: str | None = Query(default=None, alias="status"),
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """List borrowing requests received for items owned by the logged-in student."""
    query: dict = {"owner_id": current_user["_id"]}
    if status_filter:
        query["status"] = status_filter
    docs = list(db.borrow_requests.find(query).sort("created_at", DESCENDING))
    return [
        BorrowRequestResponse(**r)
        for r in hydrate_requests(db, docs, viewer_id=current_user["_id"])
    ]


@router.get("/sent", response_model=list[BorrowRequestResponse])
def get_sent_requests(
    status_filter: str | None = Query(default=None, alias="status"),
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """List borrowing requests sent by the logged-in student."""
    query: dict = {"borrower_id": current_user["_id"]}
    if status_filter:
        query["status"] = status_filter
    docs = list(db.borrow_requests.find(query).sort("created_at", DESCENDING))
    return [
        BorrowRequestResponse(**r)
        for r in hydrate_requests(db, docs, viewer_id=current_user["_id"])
    ]


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard_data(
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Return all dashboard sections for the authenticated student."""
    user_id = current_user["_id"]

    listed_docs = list(db.items.find({"owner_id": user_id}).sort("created_at", DESCENDING))
    listed_items = [serialize_item(doc, current_user) for doc in listed_docs]

    received_docs = list(
        db.borrow_requests.find({"owner_id": user_id}).sort("created_at", DESCENDING)
    )
    sent_docs = list(
        db.borrow_requests.find({"borrower_id": user_id}).sort("created_at", DESCENDING)
    )

    received_serialized = hydrate_requests(db, received_docs, viewer_id=user_id)
    sent_serialized = hydrate_requests(db, sent_docs, viewer_id=user_id)

    current_borrowed = [r for r in sent_serialized if r["status"] == "approved"]
    borrowing_history = [
        r for r in sent_serialized if r["status"] in {"returned", "rejected", "cancelled"}
    ]

    return DashboardResponse(
        listed_items=listed_items,
        received_requests=[BorrowRequestResponse(**r) for r in received_serialized],
        sent_requests=[BorrowRequestResponse(**r) for r in sent_serialized],
        current_borrowed=[BorrowRequestResponse(**r) for r in current_borrowed],
        borrowing_history=[BorrowRequestResponse(**r) for r in borrowing_history],
    )


@router.patch("/{request_id}/approve", response_model=BorrowRequestResponse)
def approve_request(
    request_id: str,
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Approve a pending borrowing request (owner only, non-overlapping dates)."""
    req_obj_id = parse_object_id(request_id, "request ID")
    req_doc = db.borrow_requests.find_one({"_id": req_obj_id})
    if not req_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found.")

    if req_doc["borrower_id"] == current_user["_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot approve your own borrowing request.",
        )

    if req_doc["owner_id"] != current_user["_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the item owner can approve this borrowing request.",
        )

    if req_doc["status"] != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve a request with status '{req_doc['status']}'.",
        )

    overlap = find_overlapping_approved_booking(
        db,
        req_doc["item_id"],
        req_doc["start_date"],
        req_doc["end_date"],
        exclude_request_id=req_obj_id,
    )
    if overlap:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Cannot approve: overlaps with an existing approved booking "
                f"({overlap['start_date']} to {overlap['end_date']})."
            ),
        )

    now = datetime.now(timezone.utc)
    db.borrow_requests.update_one(
        {"_id": req_obj_id},
        {"$set": {"status": "approved", "updated_at": now}},
    )
    updated_doc = db.borrow_requests.find_one({"_id": req_obj_id})
    return BorrowRequestResponse(
        **hydrate_requests(db, [updated_doc], viewer_id=current_user["_id"])[0]
    )


@router.patch("/{request_id}/reject", response_model=BorrowRequestResponse)
def reject_request(
    request_id: str,
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Reject a pending borrowing request (owner only)."""
    req_obj_id = parse_object_id(request_id, "request ID")
    req_doc = db.borrow_requests.find_one({"_id": req_obj_id})
    if not req_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found.")

    if req_doc["owner_id"] != current_user["_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the item owner can reject this borrowing request.",
        )

    if req_doc["status"] != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reject a request with status '{req_doc['status']}'.",
        )

    now = datetime.now(timezone.utc)
    db.borrow_requests.update_one(
        {"_id": req_obj_id},
        {"$set": {"status": "rejected", "updated_at": now}},
    )
    updated_doc = db.borrow_requests.find_one({"_id": req_obj_id})
    return BorrowRequestResponse(
        **hydrate_requests(db, [updated_doc], viewer_id=current_user["_id"])[0]
    )


@router.patch("/{request_id}/cancel", response_model=BorrowRequestResponse)
def cancel_request(
    request_id: str,
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Cancel a pending borrowing request (borrower only)."""
    req_obj_id = parse_object_id(request_id, "request ID")
    req_doc = db.borrow_requests.find_one({"_id": req_obj_id})
    if not req_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found.")

    if req_doc["borrower_id"] != current_user["_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the borrower can cancel this request.",
        )

    if req_doc["status"] != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only pending requests can be cancelled (current status: '{req_doc['status']}').",
        )

    now = datetime.now(timezone.utc)
    db.borrow_requests.update_one(
        {"_id": req_obj_id},
        {"$set": {"status": "cancelled", "updated_at": now}},
    )
    updated_doc = db.borrow_requests.find_one({"_id": req_obj_id})
    return BorrowRequestResponse(
        **hydrate_requests(db, [updated_doc], viewer_id=current_user["_id"])[0]
    )


@router.patch("/{request_id}/return", response_model=BorrowRequestResponse)
def confirm_return(
    request_id: str,
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Confirm an approved borrowed item has been returned (owner only)."""
    req_obj_id = parse_object_id(request_id, "request ID")
    req_doc = db.borrow_requests.find_one({"_id": req_obj_id})
    if not req_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found.")

    if req_doc["owner_id"] != current_user["_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the item owner can confirm that the item was returned.",
        )

    if req_doc["status"] != "approved":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only approved borrowings can be marked returned (current status: '{req_doc['status']}').",
        )

    now = datetime.now(timezone.utc)
    db.borrow_requests.update_one(
        {"_id": req_obj_id},
        {"$set": {"status": "returned", "returned_at": now, "updated_at": now}},
    )
    db.items.update_one(
        {"_id": req_doc["item_id"]},
        {"$set": {"is_available": True, "updated_at": now}},
    )

    updated_doc = db.borrow_requests.find_one({"_id": req_obj_id})
    return BorrowRequestResponse(
        **hydrate_requests(db, [updated_doc], viewer_id=current_user["_id"])[0]
    )
