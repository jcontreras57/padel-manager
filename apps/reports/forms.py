from django import forms

from apps.bookings.models import Booking
from apps.courts.models import Court


class ReportFilterForm(forms.Form):
    date_from = forms.DateField(required=False, label="Desde", widget=forms.DateInput(attrs={"type": "date"}))
    date_to = forms.DateField(required=False, label="Hasta", widget=forms.DateInput(attrs={"type": "date"}))
    court = forms.ModelChoiceField(
        required=False,
        label="Pista",
        queryset=Court.objects.all(),
        empty_label="Todas",
    )
    status = forms.ChoiceField(
        required=False,
        label="Estado",
        choices=[("", "Todos")] + list(Booking.Status.choices),
    )

    def clean(self):
        cleaned = super().clean()
        date_from = cleaned.get("date_from")
        date_to = cleaned.get("date_to")
        if date_from and date_to and date_from > date_to:
            raise forms.ValidationError("La fecha desde no puede ser posterior a la fecha hasta.")
        return cleaned


class OccupancyFilterForm(forms.Form):
    date_from = forms.DateField(required=False, label="Desde", widget=forms.DateInput(attrs={"type": "date"}))
    date_to = forms.DateField(required=False, label="Hasta", widget=forms.DateInput(attrs={"type": "date"}))
    court = forms.ModelChoiceField(
        required=False,
        label="Pista",
        queryset=Court.objects.all(),
        empty_label="Todas",
    )

    def clean(self):
        cleaned = super().clean()
        date_from = cleaned.get("date_from")
        date_to = cleaned.get("date_to")
        if date_from and date_to and date_from > date_to:
            raise forms.ValidationError("La fecha desde no puede ser posterior a la fecha hasta.")
        return cleaned
