from django.urls import path
from . import views

urlpatterns = [
    path('shows/<slug:slug>/', views.show_list, name='show_list'),
    path('seat-map/<int:show_id>/', views.seat_map, name='seat_map'),
    path('reserve-seats/', views.reserve_seats, name='reserve_seats'),
    path('summary/<str:booking_id>/', views.booking_summary, name='booking_summary'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
]