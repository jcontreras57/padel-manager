from django import forms

from .models import ClubConfig


class ClubConfigForm(forms.ModelForm):
    class Meta:
        model = ClubConfig
        fields = [
            "name",
            "legal_name",
            "cif",
            "address",
            "city",
            "postal_code",
            "phone",
            "email",
            "website",
            "opening_time",
            "closing_time",
            "slot_minutes",
            "confirmation_minutes",
            "max_advance_days",
            "timezone",
        ]
        widgets = {
            "opening_time": forms.TimeInput(attrs={"type": "time"}),
            "closing_time": forms.TimeInput(attrs={"type": "time"}),
        }
