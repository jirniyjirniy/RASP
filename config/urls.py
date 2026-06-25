"""URL configuration for the RASP lab.

The UI is a React SPA (see frontend/). Django serves the JSON API, the admin,
user-uploaded media, and — in production — the built SPA itself. In development
Vite serves the SPA on :5173 and proxies the API to Django.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path, re_path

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


urlpatterns = [
    # Django's built-in admin lives under /django-admin/ so the React admin can
    # own /admin/* (a client-side route).
    path("django-admin/", admin.site.urls),
    path("api/", include("api.urls")),
]

# Serve user-uploaded media during local/lab runs.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# SPA catch-all: anything not handled above (and not /static/, which WhiteNoise
# intercepts) returns index.html so React Router can take over.
urlpatterns += [
    re_path(r"^(?!api/|django-admin/|media/|static/).*$", spa_index),
]