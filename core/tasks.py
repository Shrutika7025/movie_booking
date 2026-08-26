import os
from celery import shared_task
from django.core.mail import EmailMessage
from django.conf import settings
from bookings.models import Booking
from .ticket_generator import generate_ticket_pdf


@shared_task(bind=True, max_retries=3)
def send_ticket_email(self, booking_id):
    """
    Celery task to generate PDF ticket and email it to user.
    Retries up to 3 times on failure.
    """
    try:
        booking = Booking.objects.get(booking_id=booking_id)
        
        # Generate PDF ticket
        pdf_path = generate_ticket_pdf(booking)
        
        # Prepare email
        subject = f"Your Movie Ticket - {booking.show.movie.title}"
        body = f"""
Dear {booking.user.email},

Your booking has been confirmed!

Booking Details:
- Booking ID: {booking.booking_id}
- Movie: {booking.show.movie.title}
- Theater: {booking.show.screen.theater.name}
- Screen: {booking.show.screen.name}
- Date: {booking.show.show_time.strftime('%B %d, %Y')}
- Time: {booking.show.show_time.strftime('%I:%M %p')}
- Total Amount: ₹{booking.total_amount}

Please find your ticket attached. Show this ticket at the theater entrance.

Enjoy your movie!
MovieBook Team
        """
        
        email = EmailMessage(
            subject=subject,
            body=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[booking.user.email],
        )
        
        # Attach PDF
        with open(pdf_path, 'rb') as f:
            email.attach(
                filename=f"ticket_{booking.booking_id}.pdf",
                content=f.read(),
                mimetype='application/pdf'
            )
        
        # Send email
        email.send(fail_silently=True)
        
        # DO NOT DELETE - Keep PDF for download_ticket view
        # if os.path.exists(pdf_path):
        #     os.remove(pdf_path)
        
        return f"Ticket emailed successfully to {booking.user.email}"
        
    except Exception as exc:
        # Retry after 60 seconds
        raise self.retry(exc=exc, countdown=60)