from django.urls import path
from . import views

urlpatterns = [
    path('pay/<str:booking_id>/', views.payment_page, name='payment_page'),
    path('success/', views.payment_success, name='payment_success'),
    path('failed/', views.payment_failed, name='payment_failed'),
    path('confirmation/<str:booking_id>/', views.booking_confirmation, name='booking_confirmation'),
    path('download-ticket/<str:booking_id>/', views.download_ticket, name='download_ticket'),
    path('webhook/razorpay/', views.razorpay_webhook, name='razorpay_webhook'),
]