#!/usr/bin/env python
"""
Test script for Celery background tasks and email notifications.
This script tests the email notification system without requiring a full booking flow.
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Add the project directory to Python path
sys.path.append('/home/victor/Desktop/Airbnb/alx_travel_app_0x03')

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'alx_travel_app.settings')
django.setup()

from django.contrib.auth.models import User
from alx_travel_app.listings.models import Listing, Booking, Payment
from alx_travel_app.listings.tasks import (
    send_booking_confirmation_email,
    send_payment_confirmation_email,
    send_host_notification_email
)

def create_test_data():
    """Create test data for testing email tasks."""
    print("Creating test data...")
    
    # Create test users
    host, created = User.objects.get_or_create(
        username='test_host',
        defaults={
            'email': 'host@example.com',
            'first_name': 'Test',
            'last_name': 'Host'
        }
    )
    
    guest, created = User.objects.get_or_create(
        username='test_guest',
        defaults={
            'email': 'guest@example.com',
            'first_name': 'Test',
            'last_name': 'Guest'
        }
    )
    
    # Create test listing
    listing, created = Listing.objects.get_or_create(
        title='Test Property',
        defaults={
            'description': 'A beautiful test property for testing',
            'price': 100.00,
            'location': 'Test City',
            'property_type': 'apartment',
            'bedrooms': 2,
            'bathrooms': 1,
            'max_guests': 4,
            'amenities': 'WiFi, Pool, Parking',
            'host': host
        }
    )
    
    # Create test booking
    check_in = datetime.now().date() + timedelta(days=7)
    check_out = check_in + timedelta(days=3)
    
    booking, created = Booking.objects.get_or_create(
        listing=listing,
        guest=guest,
        check_in=check_in,
        check_out=check_out,
        defaults={
            'total_price': 300.00,
            'status': 'confirmed',
            'special_requests': 'Test booking for email testing'
        }
    )
    
    # Create test payment
    payment, created = Payment.objects.get_or_create(
        booking=booking,
        defaults={
            'amount': 300.00,
            'customer_email': 'guest@example.com',
            'customer_name': 'Test Guest',
            'customer_phone': '+1234567890',
            'status': 'completed'
        }
    )
    
    print(f"Created test data:")
    print(f"- Host: {host.username} ({host.email})")
    print(f"- Guest: {guest.username} ({guest.email})")
    print(f"- Listing: {listing.title}")
    print(f"- Booking: {booking.id} (${booking.total_price})")
    print(f"- Payment: {payment.reference}")
    
    return host, guest, listing, booking, payment

def test_email_tasks():
    """Test all email tasks."""
    print("\n" + "="*50)
    print("TESTING CELERY EMAIL TASKS")
    print("="*50)
    
    # Create test data
    host, guest, listing, booking, payment = create_test_data()
    
    print("\n1. Testing Booking Confirmation Email...")
    try:
        result = send_booking_confirmation_email.delay(booking.id)
        print(f"   Task ID: {result.id}")
        print(f"   Status: {result.status}")
        print("   ✅ Booking confirmation email task queued successfully")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n2. Testing Payment Confirmation Email...")
    try:
        result = send_payment_confirmation_email.delay(payment.id)
        print(f"   Task ID: {result.id}")
        print(f"   Status: {result.status}")
        print("   ✅ Payment confirmation email task queued successfully")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n3. Testing Host Notification Email...")
    try:
        result = send_host_notification_email.delay(booking.id)
        print(f"   Task ID: {result.id}")
        print(f"   Status: {result.status}")
        print("   ✅ Host notification email task queued successfully")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n" + "="*50)
    print("EMAIL TASK TESTING COMPLETED")
    print("="*50)
    print("\nTo see the actual email output:")
    print("1. Start Celery worker: celery -A alx_travel_app worker -l info")
    print("2. Check the console output for email content")
    print("3. Emails will be printed to console (console backend configured)")

def test_synchronous_execution():
    """Test email tasks synchronously (without Celery)."""
    print("\n" + "="*50)
    print("TESTING SYNCHRONOUS EMAIL EXECUTION")
    print("="*50)
    
    # Create test data
    host, guest, listing, booking, payment = create_test_data()
    
    print("\n1. Testing Booking Confirmation Email (Synchronous)...")
    try:
        result = send_booking_confirmation_email(booking.id)
        print(f"   Result: {result}")
        print("   ✅ Booking confirmation email sent successfully")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n2. Testing Payment Confirmation Email (Synchronous)...")
    try:
        result = send_payment_confirmation_email(payment.id)
        print(f"   Result: {result}")
        print("   ✅ Payment confirmation email sent successfully")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n3. Testing Host Notification Email (Synchronous)...")
    try:
        result = send_host_notification_email(booking.id)
        print(f"   Result: {result}")
        print("   ✅ Host notification email sent successfully")
    except Exception as e:
        print(f"   ❌ Error: {e}")

if __name__ == "__main__":
    print("ALX Travel App - Celery Email Task Testing")
    print("=" * 50)
    
    # Test synchronous execution first
    test_synchronous_execution()
    
    # Test asynchronous execution
    test_email_tasks()
    
    print("\n" + "="*50)
    print("TESTING COMPLETED")
    print("="*50)
    print("\nNext steps:")
    print("1. Start RabbitMQ: sudo systemctl start rabbitmq-server")
    print("2. Start Celery worker: celery -A alx_travel_app worker -l info")
    print("3. Start Django server: python manage.py runserver")
    print("4. Create a booking through the API to test the full flow")
