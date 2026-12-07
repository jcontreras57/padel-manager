from django.urls import path

from .views import (
    CourtActivateView,
    CourtCreateView,
    CourtDeactivateView,
    CourtListView,
    CourtUpdateView,
)

urlpatterns = [
    path("", CourtListView.as_view(), name="court_list"),
    path("nueva/", CourtCreateView.as_view(), name="court_create"),
    path("<int:pk>/editar/", CourtUpdateView.as_view(), name="court_update"),
    path("<int:pk>/baja/", CourtDeactivateView.as_view(), name="court_deactivate"),
    path("<int:pk>/activar/", CourtActivateView.as_view(), name="court_activate"),
]
