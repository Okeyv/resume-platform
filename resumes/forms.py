from django import forms

from .models import Resume

# Подписи для выбора шаблона (карточки с радиокнопками на странице «Мои резюме»).
TEMPLATE_INFO = [
    {'value': 'classic', 'label': 'Classic', 'hint': 'Строго и спокойно'},
    {'value': 'modern', 'label': 'Modern', 'hint': 'С цветной шапкой'},
]


class ResumeForm(forms.ModelForm):
    class Meta:
        model = Resume
        fields = ['title', 'target_role', 'template']
        labels = {'title': 'Название', 'target_role': 'Целевая роль', 'template': 'Шаблон'}
        widgets = {
            'title': forms.TextInput(
                attrs={'class': 'input', 'placeholder': 'Например, Backend-разработчик'}),
            'target_role': forms.TextInput(
                attrs={'class': 'input', 'placeholder': 'Должность под вакансию'}),
        }
