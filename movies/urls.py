from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('movies/<slug:slug>/', views.movie_detail, name='movie_detail'),
    path('movies/<slug:slug>/review/', views.add_review, name='add_review'),
    path('discover/', views.movie_discovery, name='movie_discovery'),
]