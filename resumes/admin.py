from django.contrib import admin

from .models import Resume, ResumeItem

admin.site.register([Resume, ResumeItem])
