from datetime import date, time

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views import View
from django.views.generic import DetailView, ListView, TemplateView

from apps.accounts.mixins import RoleRequiredMixin
from apps.audit.models import AuditLog
from apps.core.models import ClubConfig
from apps.courts.models import Court

from .forms import BookingFilterForm, BookingForm
from .models import Booking
from .selectors import get_availability
from .services import cancel_booking, confirm_booking, create_booking, update_booking


class AvailabilityView(LoginRequiredMixin, TemplateView):
    template_name = "bookings/availability.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        raw_date = self.request.GET.get("date")
        try:
            day = date.fromisoformat(raw_date) if raw_date else timezone.localdate()
        except ValueError:
            day = timezone.localdate()
        court_id = self.request.GET.get("court") or None
        availability, config = get_availability(day, court_id)
        context.update(
            {
                "day": day,
                "courts": Court.objects.all(),
                "selected_court": int(court_id) if court_id and court_id.isdigit() else None,
                "availability": availability,
                "config": config,
            }
        )
        return context


class BookingListView(RoleRequiredMixin, ListView):
    allowed_roles = ("ADMIN", "STAFF", "MEMBER")
    model = Booking
    template_name = "bookings/booking_list.html"
    context_object_name = "bookings"
    paginate_by = 20

    def get_queryset(self):
        queryset = Booking.objects.select_related("member", "court", "created_by")
        if self.request.user.role == "MEMBER":
            queryset = queryset.filter(member__user=self.request.user)

        self.filter_form = BookingFilterForm(self.request.GET or None)
        if self.filter_form.is_valid():
            data = self.filter_form.cleaned_data
            if data.get("date_from"):
                queryset = queryset.filter(start_at__date__gte=data["date_from"])
            if data.get("date_to"):
                queryset = queryset.filter(start_at__date__lte=data["date_to"])
            if data.get("court"):
                queryset = queryset.filter(court=data["court"])
            if data.get("status"):
                queryset = queryset.filter(status=data["status"])
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_form"] = self.filter_form
        return context


class BookingCreateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF", "MEMBER")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.role == "MEMBER":
            if not getattr(request.user, "member_profile", None):
                raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        initial = {}
        raw_date = self.request.GET.get("date")
        if raw_date:
            try:
                initial["date"] = date.fromisoformat(raw_date)
            except ValueError:
                pass
        court = self.request.GET.get("court")
        if court and court.isdigit():
            initial["court"] = int(court)
        for key in ("start_time", "end_time"):
            value = self.request.GET.get(key)
            if value:
                try:
                    initial[key] = time.fromisoformat(value)
                except ValueError:
                    pass
        return initial

    def get(self, request):
        form = BookingForm(initial=self.get_initial(), user=request.user)
        return render(request, "bookings/booking_form.html", {"form": form, "config": ClubConfig.get_solo()})

    def post(self, request):
        form = BookingForm(request.POST, user=request.user)
        if form.is_valid():
            member = form.cleaned_data["member"]
            if request.user.role == "MEMBER":
                member = request.user.member_profile
            try:
                booking = create_booking(
                    member=member,
                    court=form.cleaned_data["court"],
                    start_at=form.cleaned_data["start_at"],
                    end_at=form.cleaned_data["end_at"],
                    actor=request.user,
                    notes=form.cleaned_data.get("notes", ""),
                )
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                messages.success(request, "Reserva creada. Queda pendiente de confirmación.")
                return redirect("booking_detail", pk=booking.pk)
        return render(request, "bookings/booking_form.html", {"form": form, "config": ClubConfig.get_solo()})


class BookingDetailView(RoleRequiredMixin, DetailView):
    allowed_roles = ("ADMIN", "STAFF", "MEMBER")
    model = Booking
    template_name = "bookings/booking_detail.html"
    context_object_name = "booking"

    def get_queryset(self):
        return Booking.objects.select_related("member", "court", "created_by")

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        if self.request.user.role == "MEMBER" and obj.member.user_id != self.request.user.id:
            raise PermissionDenied
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["audit_logs"] = AuditLog.objects.filter(
            entity="Booking", object_id=str(self.object.pk)
        ).select_related("actor")[:10]
        context["can_confirm"] = self.request.user.role in ("ADMIN", "STAFF") and self.object.status == Booking.Status.PENDING
        context["can_cancel"] = self.object.is_active
        return context


class BookingUpdateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF", "MEMBER")

    def get_booking(self, request, pk):
        booking = get_object_or_404(Booking.objects.select_related("member", "court"), pk=pk)
        if request.user.role == "MEMBER" and booking.member.user_id != request.user.id:
            raise PermissionDenied
        return booking

    def get(self, request, pk):
        booking = self.get_booking(request, pk)
        if not booking.is_active:
            messages.error(request, "Una reserva cancelada o caducada no se puede modificar.")
            return redirect("booking_detail", pk=booking.pk)
        local_start = timezone.localtime(booking.start_at)
        local_end = timezone.localtime(booking.end_at)
        initial = {
            "member": booking.member_id,
            "court": booking.court_id,
            "date": local_start.date(),
            "start_time": local_start.time(),
            "end_time": local_end.time(),
            "notes": booking.notes,
        }
        form = BookingForm(initial=initial, user=request.user)
        return render(request, "bookings/booking_form.html", {"form": form, "booking": booking, "config": ClubConfig.get_solo()})

    def post(self, request, pk):
        booking = self.get_booking(request, pk)
        if not booking.is_active:
            messages.error(request, "Una reserva cancelada o caducada no se puede modificar.")
            return redirect("booking_detail", pk=booking.pk)
        form = BookingForm(request.POST, user=request.user)
        if form.is_valid():
            member = form.cleaned_data["member"]
            if request.user.role == "MEMBER":
                member = request.user.member_profile
            try:
                update_booking(
                    booking=booking,
                    member=member,
                    court=form.cleaned_data["court"],
                    start_at=form.cleaned_data["start_at"],
                    end_at=form.cleaned_data["end_at"],
                    actor=request.user,
                    notes=form.cleaned_data.get("notes", ""),
                )
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                messages.success(request, "Reserva actualizada correctamente.")
                return redirect("booking_detail", pk=booking.pk)
        return render(request, "bookings/booking_form.html", {"form": form, "booking": booking, "config": ClubConfig.get_solo()})


class BookingCancelView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF", "MEMBER")
    http_method_names = ["post"]

    def post(self, request, pk):
        booking = get_object_or_404(Booking.objects.select_related("member", "court"), pk=pk)
        if request.user.role == "MEMBER" and booking.member.user_id != request.user.id:
            raise PermissionDenied
        try:
            cancel_booking(booking, request.user, reason=request.POST.get("cancel_reason", ""))
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        else:
            messages.success(request, "Reserva cancelada. La franja vuelve a estar disponible.")
        return redirect("booking_detail", pk=booking.pk)


class BookingConfirmView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    http_method_names = ["post"]

    def post(self, request, pk):
        booking = get_object_or_404(Booking, pk=pk)
        try:
            confirm_booking(booking, request.user)
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        else:
            messages.success(request, "Reserva confirmada.")
        return redirect("booking_detail", pk=booking.pk)
