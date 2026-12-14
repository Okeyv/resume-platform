from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=120, blank=True)
    headline = models.CharField(max_length=160, blank=True)    # например, Backend-разработчик
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    city = models.CharField(max_length=80, blank=True)
    summary = models.TextField(blank=True)                      # блок «О себе»
    links = models.CharField(max_length=300, blank=True)        # GitHub, LinkedIn

    def __str__(self):
        return self.full_name or str(self.user)

    @property
    def display_name(self):
        return self.full_name.strip() or self.user.get_username()

    @property
    def initials(self):
        parts = self.display_name.split()
        return ''.join(p[0] for p in parts[:2]).upper() or '?'


class Experience(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='experiences')
    company = models.CharField(max_length=120)
    position = models.CharField(max_length=120)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)          # пусто = по настоящее время
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        return f'{self.position} — {self.company}'

    @property
    def period(self):
        end = f'{self.end_date:%m.%Y}' if self.end_date else 'наст. время'
        return f'{self.start_date:%m.%Y} — {end}'


class Achievement(models.Model):
    experience = models.ForeignKey(Experience, on_delete=models.CASCADE, related_name='achievements')
    text = models.CharField(max_length=300)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.text


class Skill(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='skills')
    name = models.CharField(max_length=60)
    category = models.CharField(max_length=60, blank=True)      # языки, инструменты и т. д.
    level = models.PositiveSmallIntegerField(                   # от 1 до 5
        default=3, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.name


class Project(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='projects')
    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    url = models.URLField(blank=True)
    technologies = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.title


class Education(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='educations')
    institution = models.CharField(max_length=160)
    degree = models.CharField(max_length=160, blank=True)
    start_year = models.PositiveSmallIntegerField()
    end_year = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        ordering = ['-start_year', 'id']

    def __str__(self):
        return self.institution

    @property
    def years(self):
        return f'{self.start_year}–{self.end_year or "наст. время"}'
