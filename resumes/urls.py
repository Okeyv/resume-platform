from django.urls import path

from . import views

urlpatterns = [
    path('', views.resume_list, name='resume_list'),
    path('new/', views.resume_new, name='resume_new'),
    path('<int:pk>/', views.resume_editor, name='resume_editor'),
]
