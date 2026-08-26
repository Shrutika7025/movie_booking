from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.conf import settings
from django.utils import timezone
from bookings.models import Booking
from payments.models import Payment
import razorpay
import json
import os


@login_required
def payment_page(request, booking_id):
    booking = get_object_or_404(Booking, booking_id=booking_id, user=request.user)
    
    if booking.status != 'pending':
        messages.info(request, 'This booking is already processed.')
        return redirect('my_bookings')
    
    # Check if reservation expired
    if booking.seat_hold_expires and booking.seat_hold_expires < timezone.now():
        booking.status = 'expired'
        booking.save()
        messages.error(request, 'Your seat reservation has expired.')
        return redirect('seat_map', show_id=booking.show.id)
    
    # Create Razorpay order
    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    
    amount = int(booking.total_amount * 100)  # Convert to paise
    
    try:
        order = client.order.create({
            'amount': amount,
            'currency': 'INR',
            'receipt': booking.booking_id,
        })
        
        # Save payment record
        payment = Payment.objects.create(
            booking=booking,
            user=request.user,
            amount=booking.total_amount,
            gateway='razorpay',
            transaction_id=order['id'],
            status='pending'
        )
        
        context = {
            'booking': booking,
            'payment': payment,
            'razorpay_key_id': settings.RAZORPAY_KEY_ID,
            'order_id': order['id'],
            'amount': amount,
        }
        return render(request, 'payments/payment_page.html', context)
        
    except Exception as e:
        messages.error(request, 'Payment initialization failed. Please try again.')
        return redirect('booking_summary', booking_id=booking_id)


@login_required
def payment_success(request):
    # Get payment details from query params
    payment_id = request.GET.get('payment_id')
    order_id = request.GET.get('order_id')
    
    if payment_id and order_id:
        try:
            # Update payment status
            payment = Payment.objects.get(transaction_id=order_id)
            payment.status = 'success'
            payment.paid_at = timezone.now()
            payment.save()
            
            # Update booking status
            booking = payment.booking
            booking.status = 'confirmed'
            booking.save()
            
            # Send ticket email via Celery (fallback to sync on Render)
            from core.tasks import send_ticket_email
            if os.environ.get('RENDER'):
                send_ticket_email(booking.booking_id)
            else:
                send_ticket_email.delay(booking.booking_id)
            
            messages.success(request, 'Payment successful! Your ticket has been emailed.')
            
        except Payment.DoesNotExist:
            messages.error(request, 'Payment record not found.')
        except Exception as e:
            messages.error(request, f'Error processing payment: {str(e)}')
    
    return render(request, 'payments/payment_success.html')


@login_required
def payment_failed(request):
    # Release seats if payment failed
    order_id = request.GET.get('order_id')
    if order_id:
        try:
            payment = Payment.objects.get(transaction_id=order_id)
            booking = payment.booking
            booking.status = 'cancelled'
            booking.save()
            payment.status = 'failed'
            payment.save()
            messages.error(request, 'Payment failed. Your seats have been released.')
        except Payment.DoesNotExist:
            pass
    
    return render(request, 'payments/payment_failed.html')


@login_required
def booking_confirmation(request, booking_id):
    booking = get_object_or_404(Booking, booking_id=booking_id, user=request.user)
    return render(request, 'bookings/booking_confirmation.html', {'booking': booking})


@csrf_exempt
def razorpay_webhook(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'invalid method'}, status=405)
    
    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    
    try:
        payload = request.body
        signature = request.META.get('HTTP_X_RAZORPAY_SIGNATURE')
        
        # VERIFY WEBHOOK SIGNATURE (Security)
        client.utility.verify_webhook_signature(
            payload.decode('utf-8'), 
            signature, 
            settings.RAZORPAY_WEBHOOK_SECRET
        )
        
        data = json.loads(payload)
        
        if data.get('event') == 'payment.captured':
            payment_id = data['payload']['payment']['entity']['id']
            order_id = data['payload']['payment']['entity']['order_id']
            
            try:
                payment = Payment.objects.get(transaction_id=order_id)
                payment.status = 'success'
                payment.paid_at = timezone.now()
                payment.save()
                
                booking = payment.booking
                booking.status = 'confirmed'
                booking.save()
                
                # Send ticket email via Celery (fallback to sync on Render)
                from core.tasks import send_ticket_email
                if os.environ.get('RENDER'):
                    send_ticket_email(booking.booking_id)
                else:
                    send_ticket_email.delay(booking.booking_id)
                
            except Payment.DoesNotExist:
                return JsonResponse({'status': 'payment not found'}, status=404)
        
        return JsonResponse({'status': 'ok'})
        
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)


@login_required
def download_ticket(request, booking_id):
    """
    Generate and download PDF ticket for a confirmed booking.
    """
    from django.http import FileResponse
    from core.ticket_generator import generate_ticket_pdf
    
    booking = get_object_or_404(Booking, booking_id=booking_id, user=request.user)
    
    if booking.status != 'confirmed':
        messages.error(request, 'Ticket not available. Booking not confirmed.')
        return redirect('my_bookings')
    
    # Generate PDF
    pdf_path = generate_ticket_pdf(booking)
    
    # Serve file
    response = FileResponse(open(pdf_path, 'rb'), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="ticket_{booking.booking_id}.pdf"'
    
    # Clean up after sending (optional - can keep for cache)
    # import threading
    # threading.Timer(5.0, lambda: os.remove(pdf_path) if os.path.exists(pdf_path) else None).start()
    
    return response