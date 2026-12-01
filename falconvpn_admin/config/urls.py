from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect
from django.urls import include, path

from panel.site import falcon_admin
from panel import guide_views
import panel.admin  # noqa: F401


def home(request):
    """هدایت ریشه /falcon/ به داشبورد یا لاگین"""
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("panel:dashboard")
    return redirect("panel:login")


urlpatterns = [
    path("s/<str:token>/", guide_views.service_guide, name="service_guide"),
    path("falcon/admin/", falcon_admin.urls),
    path("falcon/", home, name="falcon_home"),
    path("falcon/", include("panel.urls")),
]

# سازگاری با ریشه‌ی قدیمی
urlpatterns += [
    path("", lambda request: redirect("/falcon/dashboard/")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
