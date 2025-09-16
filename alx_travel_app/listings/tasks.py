"""
Celery tasks for the travel app.
"""
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from .models import Payment, Booking
import logging

logger = logging.getLogger(__name__)


@shared_task
def send_payment_confirmation_email(payment_id):
    """
    Send payment confirmation email to customer.
    
    Args:
        payment_id (int): ID of the Payment instance
    """
    try:
        payment = Payment.objects.get(id=payment_id)
        booking = payment.booking
        
        # Email context
        context = {
            'customer_name': payment.customer_name,
            'booking': booking,
            'payment': payment,
            'listing': booking.listing,
            'check_in': booking.check_in,
            'check_out': booking.check_out,
            'total_price': booking.total_price,
            'payment_reference': payment.reference,
        }
        
        # Render email templates
        subject = f'Payment Confirmation - Booking Reference: {payment.reference}'
        
        # HTML email content
        html_message = render_to_string('emails/payment_confirmation.html', context)
        plain_message = strip_tags(html_message)
        
        # Send email
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[payment.customer_email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Payment confirmation email sent to {payment.customer_email} for payment {payment.reference}")
        
        return f"Email sent successfully to {payment.customer_email}"
        
    except Payment.DoesNotExist:
        logger.error(f"Payment with ID {payment_id} not found")
        return f"Payment with ID {payment_id} not found"
    except Exception as e:
        logger.error(f"Error sending payment confirmation email: {str(e)}")
        return f"Error sending email: {str(e)}"


@shared_task
def send_booking_confirmation_email(booking_id):
    """
    Send booking confirmation email to customer.
    
    Args:
        booking_id (int): ID of the Booking instance
    """
    try:
        booking = Booking.objects.get(id=booking_id)
        
        # Email context
        context = {
            'customer_name': booking.guest.get_full_name() or booking.guest.username,
            'booking': booking,
            'listing': booking.listing,
            'check_in': booking.check_in,
            'check_out': booking.check_out,
            'total_price': booking.total_price,
        }
        
        # Render email templates
        subject = f'Booking Confirmation - {booking.listing.title}'
        
        # HTML email content
        html_message = render_to_string('emails/booking_confirmation.html', context)
        plain_message = strip_tags(html_message)
        
        # Send email
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[booking.guest.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Booking confirmation email sent to {booking.guest.email} for booking {booking.id}")
        
        return f"Email sent successfully to {booking.guest.email}"
        
    except Booking.DoesNotExist:
        logger.error(f"Booking with ID {booking_id} not found")
        return f"Booking with ID {booking_id} not found"
    except Exception as e:
        logger.error(f"Error sending booking confirmation email: {str(e)}")
        return f"Error sending email: {str(e)}"


@shared_task
def send_host_notification_email(booking_id):
    """
    Send notification email to host about new booking.
    
    Args:
        booking_id (int): ID of the Booking instance
    """
    try:
        booking = Booking.objects.get(id=booking_id)
        
        # Email context
        context = {
            'host_name': booking.listing.host.get_full_name() or booking.listing.host.username,
            'booking': booking,
            'listing': booking.listing,
            'guest_name': booking.guest.get_full_name() or booking.guest.username,
            'check_in': booking.check_in,
            'check_out': booking.check_out,
            'total_price': booking.total_price,
        }
        
        # Render email templates
        subject = f'New Booking for {booking.listing.title}'
        
        # HTML email content
        html_message = render_to_string('emails/host_notification.html', context)
        plain_message = strip_tags(html_message)
        
        # Send email
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[booking.listing.host.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Host notification email sent to {booking.listing.host.email} for booking {booking.id}")
        
        return f"Email sent successfully to {booking.listing.host.email}"
        
    except Booking.DoesNotExist:
        logger.error(f"Booking with ID {booking_id} not found")
        return f"Booking with ID {booking_id} not found"
    except Exception as e:
        logger.error(f"Error sending host notification email: {str(e)}")
        return f"Error sending email: {str(e)}"




