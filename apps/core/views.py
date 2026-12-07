from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView

from apps.audit.models import AuditLog
from apps.courts.models import Court
from apps.members.models import Member


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "core/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["active_members"] = Member.objects.count()
        context["inactive_members"] = Member.all_objects.filter(is_active=False).count()
        context["active_courts"] = Court.objects.count()
        context["inactive_courts"] = Court.all_objects.filter(is_active=False).count()
        context["recent_audit"] = AuditLog.objects.select_related("actor")[:6]
        context["recent_members"] = Member.objects.all()[:5]
        context["recent_courts"] = Court.objects.all()[:5]
        context["member_profile"] = getattr(self.request.user, "member_profile", None)
        return context
