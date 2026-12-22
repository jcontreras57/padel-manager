from django import forms
from django.forms import inlineformset_factory

from .models import Coach, CoachAvailability


class CoachForm(forms.ModelForm):
    class Meta:
        model = Coach
        fields = [
            "first_name",
            "last_name",
            "dni",
            "email",
            "phone",
            "license_number",
            "specialty",
            "notes",
        ]
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_dni(self):
        return self.cleaned_data["dni"].strip().upper()


CoachAvailabilityFormSet = inlineformset_factory(
    Coach,
    CoachAvailability,
    fields=("weekday", "start_time", "end_time"),
    extra=3,
    can_delete=True,
    widgets={
        "start_time": forms.TimeInput(attrs={"type": "time"}),
        "end_time": forms.TimeInput(attrs={"type": "time"}),
    },
)
