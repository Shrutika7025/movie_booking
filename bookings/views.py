from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db import transaction
from datetime import timedelta
from decimal import Decimal
from movies.models import Movie
from .models import Show, Seat, Booking, BookingSeat, release_expired_seats


def show_list(request, slug):
    movie = get_object_or_404(Movie, slug=slug)
    shows = Show.objects.filter(movie=movie, show_time__gte=timezone.now()).order_by('show_time')
    return render(request, 'bookings/show_list.html', {'movie': movie, 'shows': shows})


@login_required
def seat_map(request, show_id):
    # Auto-release expired seats before showing map
    release_expired_seats()
    
    show = get_object_or_404(Show, id=show_id)
    seats = Seat.objects.filter(screen=show.screen).order_by('row', 'number')
    
    booked_seats = BookingSeat.objects.filter(
        booking__show=show,
        booking__status='confirmed'
    ).values_list('seat_id', flat=True)
    
    held_seats = BookingSeat.objects.filter(
        booking__show=show,
        booking__status='pending',
        booking__seat_hold_expires__gt=timezone.now()
    ).values_list('seat_id', flat=True)
    
    seat_rows = {}
    for seat in seats:
        if seat.row not in seat_rows:
            seat_rows[seat.row] = []
        seat_rows[seat.row].append({
            'id': seat.id,
            'number': seat.number,
            'type': seat.seat_type,
            'is_booked': seat.id in booked_seats,
            'is_held': seat.id in held_seats,
        })
    
    return render(request, 'bookings/seat_map.html', {
        'show': show,
        'seat_rows': seat_rows,
    })


@login_required
@transaction.atomic
def reserve_seats(request):
    if request.method != 'POST':
        return redirect('home')
    
    show_id = request.POST.get('show_id')
    seat_ids = request.POST.getlist('seats')
    
    if not seat_ids:
        messages.error(request, 'Please select at least one seat.')
        return redirect('seat_map', show_id=show_id)
    
    show = get_object_or_404(Show, id=show_id)
    
    # Release expired seats before checking availability
    release_expired_seats()
    
    for seat_id in seat_ids:
        seat = get_object_or_404(Seat, id=seat_id)
        if BookingSeat.objects.filter(
            seat=seat,
            booking__show=show,
            booking__status__in=['confirmed', 'pending']
        ).exists():
            messages.error(request, f'Seat {seat} is already booked.')
            return redirect('seat_map', show_id=show_id)
    
    total_amount = Decimal('0')
    for seat_id in seat_ids:
        seat = Seat.objects.get(id=seat_id)
        if seat.seat_type == 'vip':
            total_amount += show.ticket_price * Decimal('2')
        elif seat.seat_type == 'premium':
            total_amount += show.ticket_price * Decimal('1.5')
        else:
            total_amount += show.ticket_price
    
    booking = Booking.objects.create(
        user=request.user,
        show=show,
        total_amount=total_amount,
        status='pending',
        seat_hold_expires=timezone.now() + timedelta(minutes=2)
    )
    
    for seat_id in seat_ids:
        seat = Seat.objects.get(id=seat_id)
        if seat.seat_type == 'vip':
            price = show.ticket_price * Decimal('2')
        elif seat.seat_type == 'premium':
            price = show.ticket_price * Decimal('1.5')
        else:
            price = show.ticket_price
        BookingSeat.objects.create(booking=booking, seat=seat, price=price)
    
    messages.success(request, 'Seats reserved! Complete payment within 2 minutes.')
    return redirect('booking_summary', booking_id=booking.booking_id)


@login_required
def booking_summary(request, booking_id):
    # Auto-release expired seats
    release_expired_seats()
    
    booking = get_object_or_404(Booking, booking_id=booking_id, user=request.user)
    
    if booking.status != 'pending':
        messages.info(request, 'This booking is already processed.')
        return redirect('my_bookings')
    
    if booking.seat_hold_expires and booking.seat_hold_expires < timezone.now():
        booking.status = 'expired'
        booking.save()
        messages.error(request, 'Your seat reservation has expired. Please book again.')
        return redirect('seat_map', show_id=booking.show.id)
    
    # Calculate remaining time
    time_left = booking.seat_hold_expires - timezone.now()
    minutes_left = max(0, int(time_left.total_seconds() // 60))
    seconds_left = max(0, int(time_left.total_seconds() % 60))
    
    return render(request, 'bookings/booking_summary.html', {
        'booking': booking,
        'minutes_left': minutes_left,
        'seconds_left': seconds_left,
    })


@login_required
def my_bookings(request):
    release_expired_seats()
    bookings = Booking.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'bookings/my_bookings.html', {'bookings': bookings})