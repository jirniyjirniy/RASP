"""Security tests for vulnerability #2: improper image-upload validation.

The chat upload endpoint (POST /api/uploads/) is meant for images. In VULNERABLE
mode it accepts anything — including a malicious SVG (a real image type that can
carry JavaScript) or even raw HTML. The fix allows only raster images.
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
@override_settings(VULNERABLE=True)
def test_vulnerable_upload_accepts_malicious_svg():
    resp = APIClient().post("/api/uploads/", {"file": _svg_file()})
    assert resp.status_code == 201
    upload = Upload.objects.get()
    # Stored as-is: a script-bearing SVG served back as image/svg+xml.
    assert upload.original_name == "evil.svg"
    assert upload.file.name.endswith(".svg")
    assert upload.content_type == "image/svg+xml"


@pytest.mark.django_db
@override_settings(VULNERABLE=True)
def test_vulnerable_upload_accepts_arbitrary_html():
    resp = APIClient().post("/api/uploads/", {"file": _html_file()})
    assert resp.status_code == 201
    assert Upload.objects.get().file.name.endswith(".html")


@pytest.mark.django_db
@override_settings(VULNERABLE=False)
def test_fixed_upload_rejects_svg():
    resp = APIClient().post("/api/uploads/", {"file": _svg_file()})
    assert resp.status_code == 400
    assert Upload.objects.count() == 0


@pytest.mark.django_db
@override_settings(VULNERABLE=False)
def test_fixed_upload_rejects_html():
    resp = APIClient().post("/api/uploads/", {"file": _html_file()})
    assert resp.status_code == 400
    assert Upload.objects.count() == 0


@pytest.mark.django_db
@override_settings(VULNERABLE=False)
def test_fixed_upload_accepts_image_with_random_name():
    resp = APIClient().post("/api/uploads/", {"file": _png_file()})
    assert resp.status_code == 201
    upload = Upload.objects.get()
    assert upload.original_name == "ok.png"
    # Fix stores allowed files under a randomised name (not the original).
    assert upload.file.name.endswith(".png")
    assert "ok" not in upload.file.name.rsplit("/", 1)[-1]