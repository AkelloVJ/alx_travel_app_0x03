#!/usr/bin/env python3
"""
Test script for Chapa Payment Gateway integration.
This script demonstrates the complete payment workflow.
"""
import os
import sys
import django
import requests
import json
from decimal import Decimal

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'alx_travel_app.settings')
django.setup()

from django.contrib.auth.models import User
from alx_travel_app.listings.models import Listing, Booking, Payment
from alx_travel_app.listings.services import ChapaAPIService

def create_test_data():
    """Create test data for payment integration."""
    print("Creating test data...")
    
    # Create test user
    user, created = User.objects.get_or_create(
        username='testuser',
        defaults={
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User'
        }
    )
    if created:
        user.set_password('testpass123')
        user.save()
        print(f"Created user: {user.username}")
    else:
        print(f"Using existing user: {user.username}")
    
    # Create test listing
    listing, created = Listing.objects.get_or_create(
        title='Beautiful Apartment in Addis Ababa',
        defaults={
            'description': 'A modern apartment with stunning city views',
            'price': Decimal('1500.00'),
            'location': 'Addis Ababa, Ethiopia',
            'property_type': 'apartment',
            'bedrooms': 2,
            'bathrooms': 1,
            'max_guests': 4,
            'amenities': 'WiFi, Air Conditioning, Kitchen, Parking',
            'is_available': True,
            'host': user
        }
    )
    if created:
        print(f"Created listing: {listing.title}")
    else:
        print(f"Using existing listing: {listing.title}")
    
    # Create test booking
    from datetime import date, timedelta
    check_in = date.today() + timedelta(days=7)
    check_out = check_in + timedelta(days=3)
    
    booking, created = Booking.objects.get_or_create(
        listing=listing,
        guest=user,
        check_in=check_in,
        check_out=check_out,
        defaults={
            'total_price': Decimal('4500.00'),  # 3 nights * 1500
            'status': 'pending',
            'special_requests': 'Please ensure the apartment is clean and ready'
        }
    )
    if created:
        print(f"Created booking: {booking}")
    else:
        print(f"Using existing booking: {booking}")
    
    return user, listing, booking

def test_chapa_service():
    """Test Chapa API service directly."""
    print("\n" + "="*50)
    print("Testing Chapa API Service")
    print("="*50)
    
    try:
        chapa_service = ChapaAPIService()
        print("✓ Chapa service initialized successfully")
        
        # Test payment initiation
        payment_data = {
            'amount': 100.00,
            'currency': 'ETB',
            'reference': 'test-ref-123',
            'customer_email': 'test@example.com',
            'customer_phone': '+251911234567',
            'customer_name': 'Test User',
            'booking_title': 'Test Booking'
        }
        
        print("\nInitiating test payment...")
        result = chapa_service.initiate_payment(payment_data)
        
        if result['success']:
            print("✓ Payment initiation successful")
            print(f"  Transaction ID: {result['transaction_id']}")
            print(f"  Payment URL: {result['payment_url']}")
        else:
            print("✗ Payment initiation failed")
            print(f"  Error: {result['message']}")
            
    except Exception as e:
        print(f"✗ Error testing Chapa service: {str(e)}")

def test_payment_model():
    """Test Payment model creation."""
    print("\n" + "="*50)
    print("Testing Payment Model")
    print("="*50)
    
    user, listing, booking = create_test_data()
    
    # Create payment record
    payment = Payment.objects.create(
        booking=booking,
        amount=booking.total_price,
        customer_email='test@example.com',
        customer_phone='+251911234567',
        customer_name='Test User',
        status='pending'
    )
    
    print(f"✓ Created payment: {payment}")
    print(f"  Reference: {payment.reference}")
    print(f"  Amount: {payment.amount} {payment.currency}")
    print(f"  Status: {payment.status}")
    
    return payment

def test_api_endpoints():
    """Test payment API endpoints."""
    print("\n" + "="*50)
    print("Testing API Endpoints")
    print("="*50)
    
    base_url = "http://localhost:8000/api"
    
    # Test payment initiation endpoint
    print("\nTesting payment initiation...")
    payment_data = {
        'booking_id': 1,
        'customer_email': 'test@example.com',
        'customer_phone': '+251911234567',
        'customer_name': 'Test User',
        'return_url': 'http://localhost:3000/payment-success'
    }
    
    try:
        response = requests.post(
            f"{base_url}/payments/initiate/",
            json=payment_data,
            headers={'Content-Type': 'application/json'}
        )
        
        if response.status_code == 201:
            print("✓ Payment initiation API working")
            data = response.json()
            print(f"  Payment URL: {data.get('payment_url', 'N/A')}")
        else:
            print(f"✗ Payment initiation failed: {response.status_code}")
            print(f"  Response: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("✗ Could not connect to API server. Make sure the server is running.")
    except Exception as e:
        print(f"✗ Error testing API: {str(e)}")

def test_payment_verification():
    """Test payment verification."""
    print("\n" + "="*50)
    print("Testing Payment Verification")
    print("="*50)
    
    # Get the first payment
    try:
        payment = Payment.objects.first()
        if payment and payment.chapa_transaction_id:
            print(f"Testing verification for payment: {payment.reference}")
            
            chapa_service = ChapaAPIService()
            result = chapa_service.verify_payment(payment.chapa_transaction_id)
            
            if result['success']:
                print("✓ Payment verification successful")
                print(f"  Status: {result['status']}")
            else:
                print("✗ Payment verification failed")
                print(f"  Error: {result['message']}")
        else:
            print("No payment with transaction ID found for verification test")
            
    except Exception as e:
        print(f"✗ Error testing verification: {str(e)}")

def display_payment_summary():
    """Display summary of all payments."""
    print("\n" + "="*50)
    print("Payment Summary")
    print("="*50)
    
    payments = Payment.objects.all()
    print(f"Total payments: {payments.count()}")
    
    for payment in payments:
        print(f"\nPayment {payment.id}:")
        print(f"  Reference: {payment.reference}")
        print(f"  Amount: {payment.amount} {payment.currency}")
        print(f"  Status: {payment.status}")
        print(f"  Customer: {payment.customer_name} ({payment.customer_email})")
        print(f"  Booking: {payment.booking}")
        if payment.chapa_transaction_id:
            print(f"  Chapa Transaction ID: {payment.chapa_transaction_id}")
        if payment.paid_at:
            print(f"  Paid at: {payment.paid_at}")

def main():
    """Main test function."""
    print("Chapa Payment Gateway Integration Test")
    print("="*50)
    
    # Create test data
    create_test_data()
    
    # Test Chapa service
    test_chapa_service()
    
    # Test payment model
    payment = test_payment_model()
    
    # Test API endpoints (requires server to be running)
    test_api_endpoints()
    
    # Test payment verification
    test_payment_verification()
    
    # Display summary
    display_payment_summary()
    
    print("\n" + "="*50)
    print("Test completed!")
    print("="*50)
    print("\nTo test the full workflow:")
    print("1. Start the Django server: python manage.py runserver")
    print("2. Start Celery worker: celery -A alx_travel_app worker --loglevel=info")
    print("3. Use the API endpoints to initiate and verify payments")
    print("4. Check the admin panel for payment records")

if __name__ == "__main__":
    main()

