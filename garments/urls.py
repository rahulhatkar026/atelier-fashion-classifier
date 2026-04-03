from django.urls import path
from . import views

urlpatterns = [
    path('', views.library, name='library'),
    path('upload/', views.upload, name='upload'),
    path('garment/<int:pk>/', views.detail, name='detail'),
    path('garment/<int:pk>/annotate/', views.annotate, name='annotate'),
    path('garment/<int:pk>/reclassify/', views.reclassify, name='reclassify'),
    path('garment/<int:pk>/delete/', views.delete_garment, name='delete_garment'),
    path('api/garments/', views.api_garments, name='api_garments'),
]
