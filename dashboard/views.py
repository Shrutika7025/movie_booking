from django.shortcuts import render
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Sum, Avg, F
from django.db.models import Q
from django.utils import timezone
from django.http import HttpResponse
import csv
import json
from datetime import timedelta, datetime

from bookings.models import Booking, Show
from payments.models import Payment
from movies.models import Movie
from users.models import User


def is_admin(user):
    return user.is_staff or user.is_superuser


@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    """
    Admin Dashboard with real-time business insights.
    """
    # Date range filter
    date_range = request.GET.get('range', '30')  # default 30 days
    try:
        days = int(date_range)
    except:
        days = 30
    
    end_date = timezone.now()
    start_date = end_date - timedelta(days=days)
    
    # --- REVENUE STATS ---
    revenue_data = Payment.objects.filter(
        status='success',
        paid_at__gte=start_date,
        paid_at__lte=end_date
    ).aggregate(
        total_revenue=Sum('amount'),
        total_transactions=Count('id'),
        avg_transaction=Avg('amount')
    )
    
    total_revenue = revenue_data['total_revenue'] or 0
    total_transactions = revenue_data['total_transactions'] or 0
    avg_transaction = revenue_data['avg_transaction'] or 0
    
    # Daily revenue for chart
    daily_revenue = []
    daily_labels = []
    for i in range(days, -1, -1):
        day = end_date - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day.replace(hour=23, minute=59, second=59, microsecond=999999)
        
        day_revenue = Payment.objects.filter(
            status='success',
            paid_at__gte=day_start,
            paid_at__lte=day_end
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        daily_labels.append(day.strftime('%d %b'))
        daily_revenue.append(float(day_revenue))
    
    # --- BOOKING STATS ---
    total_bookings = Booking.objects.filter(
        created_at__gte=start_date,
        created_at__lte=end_date
    ).count()
    
    confirmed_bookings = Booking.objects.filter(
        status='confirmed',
        created_at__gte=start_date,
        created_at__lte=end_date
    ).count()
    
    cancelled_bookings = Booking.objects.filter(
        status='cancelled',
        created_at__gte=start_date,
        created_at__lte=end_date
    ).count()
    
    # --- TOP MOVIES ---
    top_movies = Movie.objects.filter(
        shows__bookings__status='confirmed',
        shows__bookings__created_at__gte=start_date,
        shows__bookings__created_at__lte=end_date
    ).annotate(
        booking_count=Count('shows__bookings'),
        total_revenue=Sum('shows__bookings__total_amount')
    ).order_by('-booking_count')[:10]
    
    # --- TOP THEATERS ---
    from bookings.models import Theater
    top_theaters = Theater.objects.filter(
        screens__shows__bookings__status='confirmed',
        screens__shows__bookings__created_at__gte=start_date,
        screens__shows__bookings__created_at__lte=end_date
    ).annotate(
        booking_count=Count('screens__shows__bookings'),
        total_revenue=Sum('screens__shows__bookings__total_amount')
    ).order_by('-booking_count')[:10]
        # --- OCCUPANCY STATS ---
    total_seats_booked = Booking.objects.filter(
        status='confirmed',
        created_at__gte=start_date,
        created_at__lte=end_date
    ).aggregate(
        total_seats=Count('booking_seats')
    )['total_seats'] or 0
    # --- USER GROWTH ---
    new_users = User.objects.filter(
        date_joined__gte=start_date,
        date_joined__lte=end_date
    ).count()
    
    total_users = User.objects.count()
    
    # --- PEAK HOURS ---
    peak_hours = Booking.objects.filter(
        created_at__gte=start_date,
        created_at__lte=end_date
    ).extra(
        select={'hour': 'EXTRACT(hour FROM created_at)'}
    ).values('hour').annotate(
        count=Count('id')
    ).order_by('-count')[:5]
    
    context = {
        'date_range': days,
        'total_revenue': total_revenue,
        'total_transactions': total_transactions,
        'avg_transaction': round(avg_transaction, 2),
        'total_bookings': total_bookings,
        'confirmed_bookings': confirmed_bookings,
        'cancelled_bookings': cancelled_bookings,
        'top_movies': top_movies,
        'top_theaters': top_theaters,
        'total_seats_booked': total_seats_booked,
        'new_users': new_users,
        'total_users': total_users,
        'peak_hours': peak_hours,
        'daily_labels': json.dumps(daily_labels),
        'daily_revenue': json.dumps(daily_revenue),
    }
    
    return render(request, 'dashboard/admin_dashboard.html', context)


@login_required
@user_passes_test(is_admin)
def export_csv(request):
    """
    Export bookings data as CSV.
    """
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="bookings_report.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Booking ID', 'User', 'Movie', 'Theater', 'Show Date', 'Show Time', 
                     'Seats', 'Amount', 'Status', 'Created At'])
    
    bookings = Booking.objects.select_related('user', 'show__movie', 'show__screen__theater').all()
    
    for booking in bookings:
        writer.writerow([
    booking.booking_id,
    booking.user.email,
    booking.show.movie.title,
    booking.show.screen.theater.name,
    booking.show.show_time.date(),   # ← FIX: .date() extracts date from show_time
    booking.show.show_time.time(),   # ← FIX: .time() extracts time from show_time
    ', '.join([f"{s.seat.row}{s.seat.number}" for s in booking.booking_seats.all()]),
    booking.total_amount,
    booking.status,
    booking.created_at.strftime('%Y-%m-%d %H:%M')
])
    
    return response