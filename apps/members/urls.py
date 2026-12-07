from django.urls import path

from .views import (
    MemberActivateView,
    MemberCreateView,
    MemberDeactivateView,
    MemberListView,
    MemberUpdateView,
)

urlpatterns = [
    path("", MemberListView.as_view(), name="member_list"),
    path("nuevo/", MemberCreateView.as_view(), name="member_create"),
    path("<int:pk>/editar/", MemberUpdateView.as_view(), name="member_update"),
    path("<int:pk>/baja/", MemberDeactivateView.as_view(), name="member_deactivate"),
    path("<int:pk>/activar/", MemberActivateView.as_view(), name="member_activate"),
]
