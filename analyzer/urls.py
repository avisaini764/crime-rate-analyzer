from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('trend/', views.trend, name='trend'),
    path('prediction/', views.prediction, name='prediction'),
    path('comparison/', views.comparison, name='comparison'),
    path('about/', views.about, name='about'),
]
