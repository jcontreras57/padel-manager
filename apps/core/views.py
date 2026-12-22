from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import TemplateView, UpdateView

from apps.accounts.mixins import RoleRequiredMixin
from apps.audit.models import AuditLog
from apps.audit.services import log_event
from apps.bookings.models import Booking
from apps.courts.models import Court
from apps.members.models import Member

from .forms import ClubConfigForm
from .models import ClubConfig


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "core/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["active_members"] = Member.objects.count()
        context["inactive_members"] = Member.all_objects.filter(is_active=False).count()
        context["active_courts"] = Court.objects.count()
        context["inactive_courts"] = Court.all_objects.filter(is_active=False).count()
        context["pending_bookings"] = Booking.objects.filter(status=Booking.Status.PENDING).count()
        context["today_bookings"] = Booking.objects.filter(
            start_at__date=timezone.localdate(),
            status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED],
        ).count()
        context["recent_audit"] = AuditLog.objects.select_related("actor")[:6]
        context["recent_members"] = Member.objects.all()[:5]
        context["recent_courts"] = Court.objects.all()[:5]
        context["member_profile"] = getattr(self.request.user, "member_profile", None)
        if self.request.user.role == "MEMBER":
            context["my_bookings"] = (
                Booking.objects.filter(member__user=self.request.user)
                .select_related("court")
                .order_by("start_at")[:5]
            )
        else:
            context["my_bookings"] = []
        return context


class ClubConfigView(RoleRequiredMixin, UpdateView):
    allowed_roles = ("ADMIN",)
    model = ClubConfig
    form_class = ClubConfigForm
    template_name = "core/club_config.html"
    success_url = reverse_lazy("club_config")

    def get_object(self, queryset=None):
        return ClubConfig.get_solo()

    def form_valid(self, form):
        response = super().form_valid(form)
        log_event(
            actor=self.request.user,
            action="UPDATE",
            entity="ClubConfig",
            object_id=self.object.pk,
            changes={"fields": form.changed_data},
            ip_address=self.request.META.get("REMOTE_ADDR"),
        )
        messages.success(self.request, "Configuración del club actualizada.")
        return response

    def form_invalid(self, form):
        messages.error(self.request, "Revisa los campos marcados.")
        return super().form_invalid(form)
