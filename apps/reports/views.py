from django.utils import timezone
from django.views.generic import TemplateView

from apps.accounts.mixins import RoleRequiredMixin

from .forms import OccupancyFilterForm, ReportFilterForm
from .selectors import occupancy_report, reservation_rows, reservation_summary


def _filters(request, form_class):
    today = timezone.localdate()
    default_from = today.replace(day=1)
    default_to = today

    if request.GET:
        form = form_class(request.GET)
        if form.is_valid():
            data = form.cleaned_data
            return (
                form,
                data.get("date_from") or default_from,
                data.get("date_to") or default_to,
                data.get("court"),
                data.get("status", ""),
            )
        return form, default_from, default_to, None, ""

    form = form_class(initial={"date_from": default_from, "date_to": default_to})
    return form, default_from, default_to, None, ""


class ReservationReportView(RoleRequiredMixin, TemplateView):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "reports/reservations.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form, date_from, date_to, court, status = _filters(self.request, ReportFilterForm)
        bookings = reservation_rows(date_from, date_to, court.pk if court else None, status or None)
        context.update(
            {
                "form": form,
                "date_from": date_from,
                "date_to": date_to,
                "bookings": bookings,
                "summary": reservation_summary(bookings),
                "total_count": bookings.count(),
            }
        )
        return context


class OccupancyReportView(RoleRequiredMixin, TemplateView):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "reports/occupancy.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form, date_from, date_to, court, _ = _filters(self.request, OccupancyFilterForm)
        report = occupancy_report(date_from, date_to, court.pk if court else None)
        context.update(
            {
                "form": form,
                "date_from": date_from,
                "date_to": date_to,
                "report": report,
            }
        )
        return context
