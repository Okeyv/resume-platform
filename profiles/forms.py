from django import forms

from .models import Profile


class StyledModelForm(forms.ModelForm):
    """Базовая форма: всем виджетам добавляется класс из site.css."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            existing = field.widget.attrs.get('class', '')
            field.widget.attrs['class'] = f'{existing} input'.strip()


class ProfileForm(StyledModelForm):
    class Meta:
        model = Profile
        fields = ['full_name', 'headline', 'email', 'phone', 'city', 'links', 'summary']
        labels = {
            'full_name': 'ФИО',
            'headline': 'Должность',
            'email': 'Email',
            'phone': 'Телефон',
            'city': 'Город',
            'links': 'Ссылки',
            'summary': 'О себе',
        }
        widgets = {'summary': forms.Textarea(attrs={'rows': 5})}
