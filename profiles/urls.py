from django.urls import path, register_converter

from . import views


class KindConverter:
    """Допускает в адресе только четыре раздела профиля."""
    regex = 'education'

    def to_python(self, value):
        return value

    def to_url(self, value):
        return value


register_converter(KindConverter, 'kind')

urlpatterns = [
    path('', views.profile_basic, name='profile'),
    path('<kind:kind>/', views.item_list, name='item_list'),
    path('<kind:kind>/add/', views.item_add, name='item_add'),
    path('<kind:kind>/<int:pk>/edit/', views.item_edit, name='item_edit'),
    path('<kind:kind>/<int:pk>/delete/', views.item_delete, name='item_delete'),
]
