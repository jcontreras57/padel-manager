from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView, View

from apps.accounts.mixins import RoleRequiredMixin
from apps.audit.services import log_event

from .forms import CoachAvailabilityFormSet, CoachForm
from .models import Coach


class CoachListView(RoleRequiredMixin, ListView):
    allowed_roles = ("ADMIN", "STAFF")
    model = Coach
    template_name = "coaches/coach_list.html"
    context_object_name = "coaches"

    def get_queryset(self):
        return Coach.all_objects.prefetch_related("availabilities")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["active_count"] = Coach.objects.count()
        context["inactive_count"] = Coach.all_objects.filter(is_active=False).count()
        return context


class CoachCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = ("ADMIN", "STAFF")
    model = Coach
    form_class = CoachForm
    template_name = "coaches/coach_form.html"
    success_url = reverse_lazy("coach_list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault(
            "availability_formset",
            CoachAvailabilityFormSet(self.request.POST or None, instance=getattr(self, "object", None)),
        )
        return context

    def post(self, request, *args, **kwargs):
        self.object = None
        form = self.get_form()
        formset = CoachAvailabilityFormSet(request.POST, instance=self.object)
        if form.is_valid() and formset.is_valid():
            return self.form_valid(form, formset)
        return self.form_invalid(form, formset)

    def form_valid(self, form, formset):
        self.object = form.save()
        formset.instance = self.object
        formset.save()
        log_event(
            actor=self.request.user,
            action="CREATE",
            entity="Coach",
            object_id=self.object.pk,
            changes={"name": self.object.full_name},
            ip_address=self.request.META.get("REMOTE_ADDR"),
        )
        messages.success(self.request, "Entrenador creado correctamente.")
        return redirect(self.success_url)

    def form_invalid(self, form, formset):
        messages.error(self.request, "Revisa los campos marcados.")
        return self.render_to_response(self.get_context_data(form=form, availability_formset=formset))


class CoachUpdateView(RoleRequiredMixin, UpdateView):
    allowed_roles = ("ADMIN", "STAFF")
    model = Coach
    form_class = CoachForm
    template_name = "coaches/coach_form.html"
    success_url = reverse_lazy("coach_list")

    def get_queryset(self):
        return Coach.all_objects.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault(
            "availability_formset",
            CoachAvailabilityFormSet(self.request.POST or None, instance=self.object),
        )
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = self.get_form()
        formset = CoachAvailabilityFormSet(request.POST, instance=self.object)
        if form.is_valid() and formset.is_valid():
            return self.form_valid(form, formset)
        return self.form_invalid(form, formset)

    def form_valid(self, form, formset):
        self.object = form.save()
        formset.instance = self.object
        formset.save()
        log_event(
            actor=self.request.user,
            action="UPDATE",
            entity="Coach",
            object_id=self.object.pk,
            changes={"fields": form.changed_data},
            ip_address=self.request.META.get("REMOTE_ADDR"),
        )
        messages.success(self.request, "Entrenador actualizado correctamente.")
        return redirect(self.success_url)

    def form_invalid(self, form, formset):
        messages.error(self.request, "Revisa los campos marcados.")
        return self.render_to_response(self.get_context_data(form=form, availability_formset=formset))


class CoachDeactivateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    http_method_names = ["post"]

    def post(self, request, pk):
        coach = get_object_or_404(Coach.all_objects, pk=pk)
        if coach.is_active:
            coach.deactivate()
            log_event(
                actor=request.user,
                action="DEACTIVATE",
                entity="Coach",
                object_id=coach.pk,
                changes={"is_active": False},
                ip_address=request.META.get("REMOTE_ADDR"),
            )
            messages.success(request, "Entrenador desactivado correctamente.")
        return redirect("coach_list")


class CoachActivateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    http_method_names = ["post"]

    def post(self, request, pk):
        coach = get_object_or_404(Coach.all_objects, pk=pk)
        if not coach.is_active:
            coach.activate()
            log_event(
                actor=request.user,
                action="ACTIVATE",
                entity="Coach",
                object_id=coach.pk,
                changes={"is_active": True},
                ip_address=request.META.get("REMOTE_ADDR"),
            )
            messages.success(request, "Entrenador reactivado correctamente.")
        return redirect("coach_list")
