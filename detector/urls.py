from django.urls import path
from . import views

urlpatterns = [
    path('', views.upload_file, name='upload'),
    path('history/', views.history_view, name='history'),
    path('delete/<int:pk>/', views.delete_file, name='delete_file'),
]
