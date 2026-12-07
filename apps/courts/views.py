from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView, View

from apps.accounts.mixins import RoleRequiredMixin
from apps.audit.services import log_event

from .forms import CourtForm
from .models import Court


class CourtListView(RoleRequiredMixin, ListView):
    allowed_roles = ("ADMIN", "STAFF")
    model = Court
    template_name = "courts/court_list.html"
    context_object_name = "courts"

    def get_queryset(self):
        return Court.all_objects.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["active_count"] = Court.objects.count()
        context["inactive_count"] = Court.all_objects.filter(is_active=False).count()
        return context


class CourtCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = ("ADMIN", "STAFF")
    model = Court
    form_class = CourtForm
    template_name = "courts/court_form.html"
    success_url = reverse_lazy("court_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        log_event(
            actor=self.request.user,
            action="CREATE",
            entity="Court",
            object_id=self.object.pk,
            changes={"name": self.object.name},
            ip_address=self.request.META.get("REMOTE_ADDR"),
        )
        messages.success(self.request, "Pista creada correctamente.")
        return response

    def form_invalid(self, form):
        messages.error(self.request, "Revisa los campos marcados.")
        return super().form_invalid(form)


class CourtUpdateView(RoleRequiredMixin, UpdateView):
    allowed_roles = ("ADMIN", "STAFF")
    model = Court
    form_class = CourtForm
    template_name = "courts/court_form.html"
    success_url = reverse_lazy("court_list")

    def get_queryset(self):
        return Court.all_objects.all()

    def form_valid(self, form):
        response = super().form_valid(form)
        log_event(
            actor=self.request.user,
            action="UPDATE",
            entity="Court",
            object_id=self.object.pk,
            changes={"fields": form.changed_data},
            ip_address=self.request.META.get("REMOTE_ADDR"),
        )
        messages.success(self.request, "Pista actualizada correctamente.")
        return response

    def form_invalid(self, form):
        messages.error(self.request, "Revisa los campos marcados.")
        return super().form_invalid(form)


class CourtDeactivateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    http_method_names = ["post"]

    def post(self, request, pk):
        court = get_object_or_404(Court.all_objects, pk=pk)
        if court.is_active:
            court.deactivate()
            log_event(
                actor=request.user,
                action="DEACTIVATE",
                entity="Court",
                object_id=court.pk,
                changes={"is_active": False},
                ip_address=request.META.get("REMOTE_ADDR"),
            )
            messages.success(request, "Pista desactivada correctamente.")
        return redirect("court_list")


class CourtActivateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    http_method_names = ["post"]

    def post(self, request, pk):
        court = get_object_or_404(Court.all_objects, pk=pk)
        if not court.is_active:
            court.activate()
            log_event(
                actor=request.user,
                action="ACTIVATE",
                entity="Court",
                object_id=court.pk,
                changes={"is_active": True},
                ip_address=request.META.get("REMOTE_ADDR"),
            )
            messages.success(request, "Pista reactivada correctamente.")
        return redirect("court_list")
