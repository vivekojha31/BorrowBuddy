from fastapi import APIRouter, Depends, HTTPException, Response, status
from pymongo.database import Database

from app.database import get_db

router = APIRouter(prefix="/uploads", tags=["Uploads"])


@router.get("/{file_id}")
def get_uploaded_image(file_id: str, db: Database = Depends(get_db)):
    """Serve an uploaded image stored in MongoDB when Cloudinary is not configured."""
    doc = db.uploads.find_one({"_id": file_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image not found.")

    return Response(
        content=bytes(doc["data"]),
        media_type=doc.get("content_type", "image/jpeg"),
        headers={"Cache-Control": "public, max-age=86400"},
    )
