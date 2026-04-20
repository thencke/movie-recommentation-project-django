from django import forms

from web.models import User

GENDER_CHOICES = [
    ("", "— Selecione o gênero —"),
    ("Male", "Masculino"),
    ("Female", "Feminino"),
    ("Other", "Outro"),
]


class UserForm(forms.ModelForm):

    class Meta:
        model = User
        fields = [
            "name",
            "age",
            "gender",
            "state",
        ]
        widgets = {
            "name": forms.TextInput(attrs={
                "class": "input w-full",
                "placeholder": "Nome completo",
            }),
            "age": forms.NumberInput(attrs={
                "class": "input w-full",
                "placeholder": "Idade",
                "min": 1,
                "max": 120,
            }),
            "gender": forms.Select(choices=GENDER_CHOICES, attrs={
                "class": "select w-full",
            }),
            "state": forms.TextInput(attrs={
                "class": "input w-full",
                "placeholder": "Ex: SP, RJ, MG...",
            }),
        }
