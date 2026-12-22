from django.urls import path

from .views import ClubConfigView, DashboardView

urlpatterns = [
    path("", DashboardView.as_view(), name="dashboard"),
    path("configuracion/", ClubConfigView.as_view(), name="club_config"),
]
