from django.urls import path

from .views import (
    AvailabilityView,
    BookingCancelView,
    BookingConfirmView,
    BookingCreateView,
    BookingDetailView,
    BookingListView,
    BookingUpdateView,
)

urlpatterns = [
    path("disponibilidad/", AvailabilityView.as_view(), name="availability"),
    path("reservas/", BookingListView.as_view(), name="booking_list"),
    path("reservas/nueva/", BookingCreateView.as_view(), name="booking_create"),
    path("reservas/<int:pk>/", BookingDetailView.as_view(), name="booking_detail"),
    path("reservas/<int:pk>/editar/", BookingUpdateView.as_view(), name="booking_update"),
    path("reservas/<int:pk>/confirmar/", BookingConfirmView.as_view(), name="booking_confirm"),
    path("reservas/<int:pk>/cancelar/", BookingCancelView.as_view(), name="booking_cancel"),
]
