from datetime import datetime

from django import forms
from django.utils import timezone

from apps.courts.models import Court
from apps.members.models import Member

from .models import Booking


class BookingForm(forms.Form):
    member = forms.ModelChoiceField(queryset=Member.objects.all(), label="Socio")
    court = forms.ModelChoiceField(queryset=Court.objects.all(), label="Pista")
    date = forms.DateField(label="Fecha", widget=forms.DateInput(attrs={"type": "date"}))
    start_time = forms.TimeField(label="Inicio", widget=forms.TimeInput(attrs={"type": "time"}))
    end_time = forms.TimeField(label="Fin", widget=forms.TimeInput(attrs={"type": "time"}))
    notes = forms.CharField(label="Observaciones", required=False, widget=forms.Textarea(attrs={"rows": 3}))

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields["member"].queryset = Member.objects.all()
        self.fields["court"].queryset = Court.objects.all()
        if user and user.is_authenticated and user.role == "MEMBER":
            profile = getattr(user, "member_profile", None)
            if profile:
                self.fields["member"].queryset = Member.objects.filter(pk=profile.pk)
                self.fields["member"].initial = profile.pk
            else:
                self.fields["member"].queryset = Member.objects.none()

    def clean(self):
        cleaned = super().clean()
        date = cleaned.get("date")
        start_time = cleaned.get("start_time")
        end_time = cleaned.get("end_time")
        if not (date and start_time and end_time):
            return cleaned

        tz = timezone.get_current_timezone()
        start_at = timezone.make_aware(datetime.combine(date, start_time), tz)
        end_at = timezone.make_aware(datetime.combine(date, end_time), tz)
        if end_at <= start_at:
            self.add_error("end_time", "La hora de fin debe ser posterior a la de inicio.")
        else:
            cleaned["start_at"] = start_at
            cleaned["end_at"] = end_at
        return cleaned


class BookingFilterForm(forms.Form):
    date_from = forms.DateField(
        required=False,
        label="Desde",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    date_to = forms.DateField(
        required=False,
        label="Hasta",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    court = forms.ModelChoiceField(
        required=False,
        label="Pista",
        queryset=Court.all_objects.all(),
        empty_label="Todas",
    )
    status = forms.ChoiceField(
        required=False,
        label="Estado",
        choices=[("", "Todas")] + list(Booking.Status.choices),
    )
