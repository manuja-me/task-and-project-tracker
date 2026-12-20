"""URL configuration for Task and Project Tracker."""
from django.conf import settings
from django.contrib import admin
from django.http import FileResponse, HttpResponse, JsonResponse
from django.urls import path, re_path


def api_fallback_404(request, *args, **kwargs):
    return JsonResponse({"code": "not_found", "message": "Endpoint not found."}, status=404)


def spa_fallback(request, *args, **kwargs):
    index_path = settings.FRONTEND_DIST_DIR / "index.html"
    if index_path.is_file():
        return FileResponse(index_path.open("rb"), content_type="text/html; charset=utf-8")
    return HttpResponse("Frontend build not found.", status=503, content_type="text/plain; charset=utf-8")


urlpatterns = [
    path("admin/", admin.site.urls),
    re_path(r"^api/.*$", api_fallback_404),
    re_path(r"^(?!api/|admin/|static/).*$", spa_fallback),
]
