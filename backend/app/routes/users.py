from fastapi import APIRouter, Depends, HTTPException, status
from pymongo import DESCENDING
from pymongo.database import Database

from app.database import get_db
from app.dependencies import get_current_user
from app.models.review import ReviewResponse, UserProfileResponse
from app.services.request_service import hydrate_requests
from app.utils.serializers import parse_object_id, serialize_review, serialize_user

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/{user_id}/profile", response_model=UserProfileResponse)
def get_user_profile(
    user_id: str,
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Get a student's profile, received ratings/reviews, and completed transaction history."""
    target_id = parse_object_id(user_id, "user ID")
    user_doc = db.users.find_one({"_id": target_id})
    if not user_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    review_docs = list(
        db.reviews.find({"reviewee_id": target_id}).sort("created_at", DESCENDING)
    )
    reviewer_ids = list({r["reviewer_id"] for r in review_docs})
    reviewers_map = {
        u["_id"]: u for u in db.users.find({"_id": {"$in": reviewer_ids}})
    } if reviewer_ids else {}

    review_req_ids = list({r["request_id"] for r in review_docs})
    req_docs_map = {
        req["_id"]: req
        for req in db.borrow_requests.find({"_id": {"$in": review_req_ids}})
    } if review_req_ids else {}
    req_item_ids = list({req["item_id"] for req in req_docs_map.values()})
    items_map = {
        item["_id"]: item
        for item in db.items.find({"_id": {"$in": req_item_ids}})
    } if req_item_ids else {}

    serialized_reviews = []
    for r in review_docs:
        req_doc = req_docs_map.get(r["request_id"])
        item_doc = items_map.get(req_doc["item_id"]) if req_doc else None
        serialized_reviews.append(
            ReviewResponse(
                **serialize_review(
                    r,
                    reviewer_doc=reviewers_map.get(r["reviewer_id"]),
                    item_name=item_doc.get("name") if item_doc else None,
                )
            )
        )

    completed_requests = list(
        db.borrow_requests.find(
            {
                "status": "returned",
                "$or": [{"owner_id": target_id}, {"borrower_id": target_id}],
            }
        ).sort("returned_at", DESCENDING)
    )
    transactions = hydrate_requests(db, completed_requests, viewer_id=current_user["_id"])

    return UserProfileResponse(
        user=serialize_user(user_doc),
        reviews=serialized_reviews,
        transactions=transactions,
    )
