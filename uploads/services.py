"""Shared upload handling for the chat image-upload feature.

Defence in depth — an upload is accepted only if ALL of these hold:
  1. extension is in the allow-list,
  2. declared Content-Type is in the allow-list,
  3. the file's actual magic bytes match a real raster image,
  4. it is within the size limit.
The file is then stored under a randomised name. This neutralises the
malicious-SVG / arbitrary-file / content-type-spoofing vectors.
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
# Maps an allowed extension to the image "kind" expected from the magic bytes.
_EXT_KIND = {
    ".png": "png",
    ".jpg": "jpeg",
    ".jpeg": "jpeg",
    ".gif": "gif",
    ".webp": "webp",
}

MAX_UPLOAD_BYTES = getattr(settings, "MAX_UPLOAD_BYTES", 5 * 1024 * 1024)


def _sniff_image(uploaded_file):
    """Return the real image kind from the file header, or None."""
    head = uploaded_file.read(12)
    uploaded_file.seek(0)
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if head[:4] == b"GIF8":
        return "gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    return None


def save_upload(uploaded_file):
    """Persist an uploaded file.

    Returns (upload, error). On success `upload` is the Upload instance and
    `error` is None; on rejection `upload` is None and `error` is a message.
    """
    original_name = uploaded_file.name
    ext = os.path.splitext(original_name)[1].lower()

    if uploaded_file.size > MAX_UPLOAD_BYTES:
        return None, "File is too large."

    if ext not in ALLOWED_EXTENSIONS or uploaded_file.content_type not in ALLOWED_CONTENT_TYPES:
        return None, f"File type '{ext or uploaded_file.content_type}' is not allowed."

    # Trust the bytes, not the extension/Content-Type the client claimed.
    kind = _sniff_image(uploaded_file)
    if kind is None or kind != _EXT_KIND.get(ext):
        return None, "File content is not a valid image."

    uploaded_file.name = f"{uuid.uuid4().hex}{ext}"
    upload = Upload.objects.create(
        file=uploaded_file,
        original_name=original_name,
        content_type=uploaded_file.content_type or "",
        size=uploaded_file.size,
    )
    return upload, None