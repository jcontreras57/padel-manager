from django import forms

from .models import Court


class CourtForm(forms.ModelForm):
    class Meta:
        model = Court
        fields = ["name", "court_type", "surface", "observations"]
        widgets = {
            "observations": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_name(self):
        return self.cleaned_data["name"].strip()
