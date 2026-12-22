from django.urls import path

from .views import (
    CoachActivateView,
    CoachCreateView,
    CoachDeactivateView,
    CoachListView,
    CoachUpdateView,
)

urlpatterns = [
    path("", CoachListView.as_view(), name="coach_list"),
    path("nuevo/", CoachCreateView.as_view(), name="coach_create"),
    path("<int:pk>/editar/", CoachUpdateView.as_view(), name="coach_update"),
    path("<int:pk>/baja/", CoachDeactivateView.as_view(), name="coach_deactivate"),
    path("<int:pk>/activar/", CoachActivateView.as_view(), name="coach_activate"),
]
