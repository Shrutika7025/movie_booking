from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
import uuid


class Theater(models.Model):
    name = models.CharField(max_length=200)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)

    def __str__(self):
        return self.name


class Screen(models.Model):
    theater = models.ForeignKey(Theater, on_delete=models.CASCADE, related_name='screens')
    name = models.CharField(max_length=50)
    total_seats = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.theater.name} - {self.name}"


class Show(models.Model):
    movie = models.ForeignKey('movies.Movie', on_delete=models.CASCADE, related_name='shows')
    screen = models.ForeignKey(Screen, on_delete=models.CASCADE, related_name='shows')
    show_time = models.DateTimeField()
    ticket_price = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        ordering = ['show_time']

    def __str__(self):
        return f"{self.movie.title} - {self.screen} - {self.show_time}"


class Seat(models.Model):
    SEAT_TYPES = [
        ('regular', 'Regular'),
        ('premium', 'Premium'),
        ('vip', 'VIP'),
    ]

    screen = models.ForeignKey(Screen, on_delete=models.CASCADE, related_name='seats')
    row = models.CharField(max_length=5)
    number = models.CharField(max_length=5)
    seat_type = models.CharField(max_length=20, choices=SEAT_TYPES, default='regular')

    class Meta:
        unique_together = ['screen', 'row', 'number']

    def __str__(self):
        return f"{self.row}{self.number}"

    def is_available(self, show):
        """Check if seat is available for a specific show"""
        from .models import Booking, BookingSeat
        release_expired_seats()
        
        # Check if seat is booked or held for this show
        occupied = BookingSeat.objects.filter(
            seat=self,
            booking__show=show,
            booking__status__in=['confirmed', 'pending']
        ).exists()
        return not occupied


class Booking(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
    ]

    booking_id = models.CharField(max_length=20, unique=True, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookings')
    show = models.ForeignKey(Show, on_delete=models.CASCADE, related_name='bookings')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    seat_hold_expires = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.booking_id:
            self.booking_id = f"BK{uuid.uuid4().hex[:8].upper()}"
        # Set 2-minute expiry for pending bookings
        if self.status == 'pending' and not self.seat_hold_expires:
            self.seat_hold_expires = timezone.now() + timedelta(minutes=2)
        super().save(*args, **kwargs)

    def is_expired(self):
        """Check if pending booking exceeded 2 minutes"""
        if self.status == 'pending' and self.seat_hold_expires:
            return timezone.now() > self.seat_hold_expires
        return False

    def __str__(self):
        return self.booking_id


class BookingSeat(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='booking_seats')
    seat = models.ForeignKey(Seat, on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        unique_together = ['booking', 'seat']

    def __str__(self):
        return f"{self.booking.booking_id} - {self.seat}"


def release_expired_seats():
    """Release seats from expired pending bookings"""
    expired_bookings = Booking.objects.filter(
        status='pending',
        seat_hold_expires__lt=timezone.now()
    )
    count = expired_bookings.update(status='expired')
    return count