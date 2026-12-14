from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('profile/', include('profiles.urls')),
    path('resumes/', include('resumes.urls')),
    path('', include('accounts.urls')),
]
