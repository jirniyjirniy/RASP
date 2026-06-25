"""Shared upload handling for the (vulnerable) file-upload feature.

Used by the chat widget's image-upload endpoint. In VULNERABLE mode any file
is accepted and stored as-is; the fix applies an extension/content-type
allow-list and a randomised filename.
"""
import os
import uuid

from django.conf import settings

from .models import Upload

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
ALLOWED_CONTENT_TYPES = {
    "image/png",
    "image/jpeg",
    "image/gif",
    "image/webp",
}


def save_upload(uploaded_file):
    """Persist an uploaded file.

    Returns (upload, error). On success `upload` is the Upload instance and
    `error` is None; on rejection `upload` is None and `error` is a message.
    """
    original_name = uploaded_file.name
    ext = os.path.splitext(original_name)[1].lower()

    if not settings.VULNERABLE:
        # === FIX === only allow real images; store under a random safe name.
        if (
            ext not in ALLOWED_EXTENSIONS
            or uploaded_file.content_type not in ALLOWED_CONTENT_TYPES
        ):
            return None, f"File type '{ext or uploaded_file.content_type}' is not allowed."
        uploaded_file.name = f"{uuid.uuid4().hex}{ext}"

    # === VULNERABLE === no validation; stored exactly as received.
    upload = Upload.objects.create(
        file=uploaded_file,
        original_name=original_name,
        content_type=uploaded_file.content_type or "",
        size=uploaded_file.size,
    )
    return upload, None