from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("apps.accounts.urls")),
    path("", include("apps.core.urls")),
    path("socios/", include("apps.members.urls")),
    path("pistas/", include("apps.courts.urls")),
    path("entrenadores/", include("apps.coaches.urls")),
    path("", include("apps.bookings.urls")),
    path("auditoria/", include("apps.audit.urls")),
    path("informes/", include("apps.reports.urls")),
]
