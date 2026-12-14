from django.contrib import admin

from .models import Achievement, Education, Experience, Profile, Project, Skill

admin.site.register([Profile, Experience, Achievement, Skill, Project, Education])
