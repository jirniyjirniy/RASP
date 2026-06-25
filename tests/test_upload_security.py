"""Security tests for vulnerability #2: image-upload validation — FIXED branch.

The chat upload endpoint (POST /api/uploads/) must accept only raster images and
reject everything else (SVG, HTML, any non-image) regardless of the VULNERABLE
flag — the insecure bypass has been removed.
"""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APIClient

from uploads.models import Upload

EVIL_SVG = (
    b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)">'
    b"<script>alert(document.cookie)</script></svg>"
)


def _svg_file():
    return SimpleUploadedFile("evil.svg", EVIL_SVG, content_type="image/svg+xml")


def _html_file():
    return SimpleUploadedFile(
        "evil.html", b"<script>alert(1)</script>", content_type="text/html"
    )


def _png_file():
    return SimpleUploadedFile("ok.png", b"\x89PNG\r\n\x1a\n fake", content_type="image/png")


@pytest.mark.django_db
def test_upload_rejects_malicious_svg():
    resp = APIClient().post("/api/uploads/", {"file": _svg_file()})
    assert resp.status_code == 400
    assert Upload.objects.count() == 0


@pytest.mark.django_db
def test_upload_rejects_html():
    resp = APIClient().post("/api/uploads/", {"file": _html_file()})
    assert resp.status_code == 400
    assert Upload.objects.count() == 0


@pytest.mark.django_db
@override_settings(VULNERABLE=True)
def test_bypass_is_gone_even_with_flag_on():
    """Setting VULNERABLE=True must NOT re-enable the unrestricted upload."""
    resp = APIClient().post("/api/uploads/", {"file": _svg_file()})
    assert resp.status_code == 400
    assert Upload.objects.count() == 0


@pytest.mark.django_db
def test_upload_rejects_fake_image_by_content():
    """A file named .png with a valid image Content-Type but script content is
    rejected by magic-byte verification (no content-type/extension spoofing)."""
    fake = SimpleUploadedFile(
        "ok.png", b"<script>alert(1)</script>", content_type="image/png"
    )
    resp = APIClient().post("/api/uploads/", {"file": fake})
    assert resp.status_code == 400
    assert Upload.objects.count() == 0


@pytest.mark.django_db
def test_upload_accepts_image_with_random_name():
    resp = APIClient().post("/api/uploads/", {"file": _png_file()})
    assert resp.status_code == 201
    upload = Upload.objects.get()
    assert upload.original_name == "ok.png"
    assert upload.file.name.endswith(".png")
    # Stored under a randomised name, not the original.
    assert "ok" not in upload.file.name.rsplit("/", 1)[-1]