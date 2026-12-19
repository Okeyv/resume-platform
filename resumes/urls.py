from django.urls import path

from . import views

urlpatterns = [
    path('', views.resume_list, name='resume_list'),
    path('new/', views.resume_new, name='resume_new'),
    path('<int:pk>/', views.resume_editor, name='resume_editor'),
    path('<int:pk>/preview/', views.resume_preview, name='resume_preview'),
    path('<int:pk>/toggle/<int:item_id>/', views.item_toggle, name='item_toggle'),
    path('<int:pk>/move/<int:item_id>/up/', views.item_move, {'direction': 'up'}, name='item_up'),
    path('<int:pk>/move/<int:item_id>/down/', views.item_move, {'direction': 'down'}, name='item_down'),
    path('<int:pk>/text/<int:item_id>/', views.item_text, name='item_text'),
    path('<int:pk>/template/', views.set_template, name='set_template'),
    path('<int:pk>/pdf/', views.resume_pdf, name='resume_pdf'),
]
