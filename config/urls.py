"""URL configuration for the RASP lab.

The UI is a React SPA (see frontend/). Django serves the JSON API, the admin,
user-uploaded media, and — in production — the built SPA itself. In development
Vite serves the SPA on :5173 and proxies the API to Django.
"""

import mimetypes
import os

from django.conf import settings
from django.contrib import admin
from django.core.exceptions import SuspiciousFileOperation
from django.http import FileResponse, Http404, HttpResponse
from django.urls import include, path, re_path
from django.utils._os import safe_join

INDEX_HTML = settings.STATIC_ROOT / "index.html"


def spa_index(request):
    """Serve the built SPA's index.html for any client-side route."""
    if INDEX_HTML.exists():
        return HttpResponse(INDEX_HTML.read_bytes(), content_type="text/html")
    return HttpResponse(
        "Frontend not built. Run the Vite dev server (cd frontend && npm run dev) "
        "or build it (npm run build) and collectstatic.",
        content_type="text/plain",
    )


def serve_media(request, path):
    """Serve user-uploaded media safely (works with DEBUG=False).

    - path-traversal safe (safe_join)
    - X-Content-Type-Options: nosniff so the browser won't MIME-sniff a file
      into something executable.
    """
    try:
        full = safe_join(settings.MEDIA_ROOT, path)
    except SuspiciousFileOperation:
        raise Http404
    if not os.path.isfile(full):
        raise Http404
    content_type, _ = mimetypes.guess_type(full)
    response = FileResponse(
        open(full, "rb"), content_type=content_type or "application/octet-stream"
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Disposition"] = "inline"
    return response


urlpatterns = [
    # Django's built-in admin lives under /django-admin/ so the React admin can
    # own /admin/* (a client-side route).
    path("django-admin/", admin.site.urls),
    path("api/", include("api.urls")),
    re_path(r"^media/(?P<path>.*)$", serve_media),
]

# SPA catch-all: anything not handled above (and not /static/, which WhiteNoise
# intercepts) returns index.html so React Router can take over.
urlpatterns += [
    re_path(r"^(?!api/|django-admin/|media/|static/).*$", spa_index),
]