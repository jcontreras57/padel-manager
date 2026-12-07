from django.db.models import Q
from django.views.generic import ListView

from apps.accounts.mixins import RoleRequiredMixin

from .models import AuditLog


class AuditListView(RoleRequiredMixin, ListView):
    allowed_roles = ("ADMIN",)
    model = AuditLog
    template_name = "audit/audit_list.html"
    context_object_name = "logs"
    paginate_by = 30

    def get_queryset(self):
        queryset = AuditLog.objects.select_related("actor")
        query = self.request.GET.get("q", "").strip()
        if query:
            queryset = queryset.filter(
                Q(entity__icontains=query)
                | Q(action__icontains=query)
                | Q(actor__username__icontains=query)
            )
        return queryset
