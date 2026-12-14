from django.urls import path

from . import views


urlpatterns = [
    path('', views.profile_basic, name='profile'),
]
