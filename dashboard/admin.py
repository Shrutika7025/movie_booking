from django.contrib import admin
from .models import DailyRevenue


@admin.register(DailyRevenue)
class DailyRevenueAdmin(admin.ModelAdmin):
    list_display = ['date', 'total_bookings', 'total_revenue', 'total_tickets_sold']
    list_filter = ['date']
    ordering = ['-date']