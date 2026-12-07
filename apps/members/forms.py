from django import forms

from .models import Member


class MemberForm(forms.ModelForm):
    class Meta:
        model = Member
        fields = [
            "member_number",
            "first_name",
            "last_name",
            "dni",
            "email",
            "phone",
            "address",
            "city",
            "postal_code",
            "birth_date",
            "join_date",
            "notes",
        ]
        widgets = {
            "birth_date": forms.DateInput(attrs={"type": "date"}),
            "join_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_dni(self):
        return self.cleaned_data["dni"].strip().upper()

    def clean_member_number(self):
        return self.cleaned_data["member_number"].strip().upper()


class MemberSearchForm(forms.Form):
    q = forms.CharField(
        required=False,
        label="Buscar",
        widget=forms.TextInput(attrs={"placeholder": "Nombre, DNI o número de socio"}),
    )
    status = forms.ChoiceField(
        required=False,
        label="Estado",
        choices=[
            ("active", "Activos"),
            ("inactive", "Inactivos"),
            ("all", "Todos"),
        ],
    )
