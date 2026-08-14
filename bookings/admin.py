from django.contrib import admin
from .models import Theater, Screen, Show, Seat, Booking, BookingSeat


@admin.register(Theater)
class TheaterAdmin(admin.ModelAdmin):
    list_display = ['name', 'city', 'state']
    search_fields = ['name', 'city']


@admin.register(Screen)
class ScreenAdmin(admin.ModelAdmin):
    list_display = ['theater', 'name', 'total_seats']


@admin.register(Show)
class ShowAdmin(admin.ModelAdmin):
    list_display = ['movie', 'screen', 'show_time', 'ticket_price']
    list_filter = ['show_time']


@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display = ['screen', 'row', 'number', 'seat_type']
    list_filter = ['seat_type']


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['booking_id', 'user', 'show', 'status', 'total_amount', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['booking_id', 'user__email']


@admin.register(BookingSeat)
class BookingSeatAdmin(admin.ModelAdmin):
    list_display = ['booking', 'seat', 'price']