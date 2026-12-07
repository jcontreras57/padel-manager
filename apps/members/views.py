from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView, View

from apps.accounts.mixins import RoleRequiredMixin
from apps.audit.services import log_event

from .forms import MemberForm, MemberSearchForm
from .models import Member


class MemberListView(RoleRequiredMixin, ListView):
    allowed_roles = ("ADMIN", "STAFF")
    model = Member
    template_name = "members/member_list.html"
    context_object_name = "members"
    paginate_by = 20

    def get_queryset(self):
        status = self.request.GET.get("status", "active")
        if status == "all":
            queryset = Member.all_objects.all()
        elif status == "inactive":
            queryset = Member.all_objects.filter(is_active=False)
        else:
            queryset = Member.objects.all()

        query = self.request.GET.get("q", "").strip()
        if query:
            queryset = queryset.filter(
                Q(member_number__icontains=query)
                | Q(first_name__icontains=query)
                | Q(last_name__icontains=query)
                | Q(dni__icontains=query)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_form"] = MemberSearchForm(self.request.GET or None)
        context["current_status"] = self.request.GET.get("status", "active")
        context["active_count"] = Member.objects.count()
        context["inactive_count"] = Member.all_objects.filter(is_active=False).count()
        return context


class MemberCreateView(RoleRequiredMixin, CreateView):
    allowed_roles = ("ADMIN", "STAFF")
    model = Member
    form_class = MemberForm
    template_name = "members/member_form.html"
    success_url = reverse_lazy("member_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        log_event(
            actor=self.request.user,
            action="CREATE",
            entity="Member",
            object_id=self.object.pk,
            changes={
                "member_number": self.object.member_number,
                "name": self.object.full_name,
            },
            ip_address=self.request.META.get("REMOTE_ADDR"),
        )
        messages.success(self.request, "Socio creado correctamente.")
        return response

    def form_invalid(self, form):
        messages.error(self.request, "Revisa los campos marcados.")
        return super().form_invalid(form)


class MemberUpdateView(RoleRequiredMixin, UpdateView):
    allowed_roles = ("ADMIN", "STAFF")
    model = Member
    form_class = MemberForm
    template_name = "members/member_form.html"
    success_url = reverse_lazy("member_list")

    def get_queryset(self):
        return Member.all_objects.all()

    def form_valid(self, form):
        response = super().form_valid(form)
        log_event(
            actor=self.request.user,
            action="UPDATE",
            entity="Member",
            object_id=self.object.pk,
            changes={"fields": form.changed_data},
            ip_address=self.request.META.get("REMOTE_ADDR"),
        )
        messages.success(self.request, "Socio actualizado correctamente.")
        return response

    def form_invalid(self, form):
        messages.error(self.request, "Revisa los campos marcados.")
        return super().form_invalid(form)


class MemberDeactivateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    http_method_names = ["post"]

    def post(self, request, pk):
        member = get_object_or_404(Member.all_objects, pk=pk)
        if member.is_active:
            member.deactivate()
            log_event(
                actor=request.user,
                action="DEACTIVATE",
                entity="Member",
                object_id=member.pk,
                changes={"is_active": False},
                ip_address=request.META.get("REMOTE_ADDR"),
            )
            messages.success(request, "Socio dado de baja correctamente.")
        return redirect("member_list")


class MemberActivateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    http_method_names = ["post"]

    def post(self, request, pk):
        member = get_object_or_404(Member.all_objects, pk=pk)
        if not member.is_active:
            member.activate()
            log_event(
                actor=request.user,
                action="ACTIVATE",
                entity="Member",
                object_id=member.pk,
                changes={"is_active": True},
                ip_address=request.META.get("REMOTE_ADDR"),
            )
            messages.success(request, "Socio reactivado correctamente.")
        return redirect("member_list")
