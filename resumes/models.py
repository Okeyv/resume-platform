from django.conf import settings
from django.db import models


class Resume(models.Model):
    TEMPLATES = [('classic', 'Classic'), ('modern', 'Modern')]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='resumes')
    title = models.CharField(max_length=120)                    # например, Backend-разработчик
    target_role = models.CharField(max_length=120, blank=True)
    template = models.CharField(max_length=20, choices=TEMPLATES, default='classic')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']

    def __str__(self):
        return self.title


class ResumeItem(models.Model):
    TYPES = [('experience', 'Опыт'), ('skill', 'Навык'),
             ('project', 'Проект'), ('education', 'Образование')]

    resume = models.ForeignKey(Resume, on_delete=models.CASCADE, related_name='items')
    item_type = models.CharField(max_length=20, choices=TYPES)
    item_id = models.PositiveIntegerField()                     # id записи профиля: ссылка, не копия
    position = models.PositiveIntegerField(default=0)
    is_visible = models.BooleanField(default=True)
    text_override = models.TextField(blank=True)                # свой текст для этого резюме

    class Meta:
        ordering = ['position', 'id']
        unique_together = [('resume', 'item_type', 'item_id')]

    def __str__(self):
        return f'{self.item_type}#{self.item_id} в «{self.resume}»'
