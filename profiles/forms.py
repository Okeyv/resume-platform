import datetime

from django import forms

from .models import Achievement, Education, Experience, Profile, Project, Skill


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


class ExperienceForm(StyledModelForm):
    class Meta:
        model = Experience
        fields = ['position', 'company', 'start_date', 'end_date', 'description']
        labels = {
            'position': 'Должность',
            'company': 'Компания',
            'start_date': 'Начало работы',
            'end_date': 'Окончание (пусто — по настоящее время)',
            'description': 'Чем занимались',
        }
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'end_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'description': forms.Textarea(attrs={'rows': 4}),
        }

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get('start_date'), cleaned.get('end_date')
        if start and end and end < start:
            self.add_error('end_date', 'Дата окончания раньше даты начала.')
        return cleaned


class AchievementForm(forms.ModelForm):
    class Meta:
        model = Achievement
        fields = ['text']
        widgets = {
            'text': forms.TextInput(
                attrs={'class': 'input input--dark', 'placeholder': 'Что сделали и к чему это привело',
                       'maxlength': 300}
            )
        }


class SkillForm(StyledModelForm):
    level = forms.TypedChoiceField(
        label='Уровень',
        choices=[(i, f'{i} из 5') for i in range(1, 6)],
        coerce=int,
        initial=3,
    )

    class Meta:
        model = Skill
        fields = ['name', 'category', 'level']
        labels = {'name': 'Название', 'category': 'Категория (необязательно)'}


class ProjectForm(StyledModelForm):
    class Meta:
        model = Project
        fields = ['title', 'technologies', 'url', 'description']
        labels = {
            'title': 'Название',
            'technologies': 'Технологии',
            'url': 'Ссылка',
            'description': 'Описание',
        }
        widgets = {'description': forms.Textarea(attrs={'rows': 4})}


class EducationForm(StyledModelForm):
    class Meta:
        model = Education
        fields = ['institution', 'degree', 'start_year', 'end_year']
        labels = {
            'institution': 'Учебное заведение',
            'degree': 'Специальность',
            'start_year': 'Год начала',
            'end_year': 'Год окончания (пусто — учусь сейчас)',
        }
        widgets = {
            'start_year': forms.NumberInput(attrs={'min': 1950, 'max': 2100}),
            'end_year': forms.NumberInput(attrs={'min': 1950, 'max': 2100}),
        }

    def _check_year(self, field):
        value = self.cleaned_data.get(field)
        limit = datetime.date.today().year + 10
        if value is not None and not 1950 <= value <= limit:
            raise forms.ValidationError(f'Укажите год от 1950 до {limit}.')
        return value

    def clean_start_year(self):
        return self._check_year('start_year')

    def clean_end_year(self):
        return self._check_year('end_year')

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get('start_year'), cleaned.get('end_year')
        if start and end and end < start:
            self.add_error('end_year', 'Год окончания раньше года начала.')
        return cleaned
