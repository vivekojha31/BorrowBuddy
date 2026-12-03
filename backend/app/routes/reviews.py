from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.database import get_db
from app.dependencies import get_current_user
from app.models.review import CreateReviewRequest, ReviewResponse
from app.utils.serializers import parse_object_id, serialize_review

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.post("", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
def create_review(
    payload: CreateReviewRequest,
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Submit a rating & review for a completed (returned) borrowing transaction."""
    req_obj_id = parse_object_id(payload.request_id, "request ID")
    req_doc = db.borrow_requests.find_one({"_id": req_obj_id})
    if not req_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Borrowing request not found.")

    if req_doc["status"] != "returned":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reviews can only be submitted after the item has been returned.",
        )

    reviewer_id = current_user["_id"]
    if reviewer_id == req_doc["borrower_id"]:
        reviewee_id = req_doc["owner_id"]
    elif reviewer_id == req_doc["owner_id"]:
        reviewee_id = req_doc["borrower_id"]
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You were not a participant in this borrowing transaction.",
        )

    review_doc = {
        "request_id": req_obj_id,
        "reviewer_id": reviewer_id,
        "reviewee_id": reviewee_id,
        "rating": payload.rating,
        "comment": payload.comment,
        "created_at": datetime.now(timezone.utc),
    }

    try:
        result = db.reviews.insert_one(review_doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already submitted a review for this transaction.",
        ) from exc

    review_doc["_id"] = result.inserted_id

    # Recalculate reviewee rating stats accurately
    all_reviews = list(db.reviews.find({"reviewee_id": reviewee_id}, {"rating": 1}))
    rating_count = len(all_reviews)
    rating_avg = (
        round(sum(r["rating"] for r in all_reviews) / rating_count, 2)
        if rating_count > 0
        else 0.0
    )
    db.users.update_one(
        {"_id": reviewee_id},
        {"$set": {"rating_avg": rating_avg, "rating_count": rating_count}},
    )

    item_doc = db.items.find_one({"_id": req_doc["item_id"]}, {"name": 1})
    return ReviewResponse(
        **serialize_review(
            review_doc,
            reviewer_doc=current_user,
            item_name=item_doc.get("name") if item_doc else None,
        )
    )
