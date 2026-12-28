from django.urls import path

from .views import OccupancyReportView, ReservationReportView

urlpatterns = [
    path("reservas/", ReservationReportView.as_view(), name="report_reservations"),
    path("ocupacion/", OccupancyReportView.as_view(), name="report_occupancy"),
]
