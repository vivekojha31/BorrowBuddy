from pathlib import Path
import uuid
from bson.binary import Binary
import cloudinary
import cloudinary.uploader
from fastapi import HTTPException, UploadFile, status

from app.config import get_settings
from app.database import get_db

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp", "image/gif"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
LOCAL_UPLOADS_DIR = Path(__file__).resolve().parent.parent.parent / "uploads"


def _has_cloudinary_credentials() -> bool:
    settings = get_settings()
    return bool(
        settings.CLOUDINARY_CLOUD_NAME
        and settings.CLOUDINARY_API_KEY
        and settings.CLOUDINARY_API_SECRET
        and not settings.CLOUDINARY_CLOUD_NAME.startswith("your_")
    )


def _configure_cloudinary() -> None:
    settings = get_settings()
    if not _has_cloudinary_credentials():
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Image upload service (Cloudinary) is not configured on the server.",
        )

    cloudinary.config(
        cloud_name=settings.CLOUDINARY_CLOUD_NAME,
        api_key=settings.CLOUDINARY_API_KEY,
        api_secret=settings.CLOUDINARY_API_SECRET,
        secure=True,
    )


async def upload_image(file: UploadFile, folder: str = "borrowbuddy/items") -> tuple[str, str]:
    """Validate and upload an image to Cloudinary, or store in MongoDB fallback when unconfigured."""
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Please upload a JPEG, PNG, WebP, or GIF image.",
        )

    contents = await file.read()
    if not contents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )
    if len(contents) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image size must not exceed 5 MB.",
        )

    if not _has_cloudinary_credentials():
        file_id = uuid.uuid4().hex
        db = get_db()
        db.uploads.insert_one(
            {
                "_id": file_id,
                "folder": folder,
                "content_type": file.content_type,
                "data": Binary(contents),
            }
        )
        return f"/api/uploads/{file_id}", f"db:{file_id}"

    _configure_cloudinary()

    try:
        result = cloudinary.uploader.upload(
            contents,
            folder=folder,
            resource_type="image",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to upload image to Cloudinary.",
        ) from exc

    secure_url = result.get("secure_url")
    public_id = result.get("public_id")
    if not secure_url or not public_id:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Cloudinary returned an incomplete upload response.",
        )
    return secure_url, public_id


async def upload_item_image(file: UploadFile) -> tuple[str, str]:
    """Validate and upload an item image to Cloudinary or fallback storage."""
    return await upload_image(file, folder="borrowbuddy/items")


async def upload_profile_image(file: UploadFile) -> tuple[str, str]:
    """Validate and upload a student photograph to Cloudinary or fallback storage."""
    return await upload_image(file, folder="borrowbuddy/avatars")


def delete_item_image(public_id: str | None) -> None:
    """Best-effort removal of an image from Cloudinary or fallback storage."""
    if not public_id:
        return
    if public_id.startswith("db:"):
        file_id = public_id.removeprefix("db:")
        try:
            get_db().uploads.delete_one({"_id": file_id})
        except Exception:
            pass
        return
    if public_id.startswith("local:"):
        filename = public_id.removeprefix("local:")
        try:
            (LOCAL_UPLOADS_DIR / filename).unlink(missing_ok=True)
        except Exception:
            pass
        return
    try:
        _configure_cloudinary()
        cloudinary.uploader.destroy(public_id, resource_type="image")
    except Exception:
        pass
