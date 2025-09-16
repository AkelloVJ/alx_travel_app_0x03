# Chapa Payment Gateway Integration

This document describes the integration of Chapa Payment Gateway into the Django travel booking application.

## Overview

The payment integration allows users to make secure payments for their bookings using the Chapa Payment Gateway. The system handles payment initiation, verification, and status updates with comprehensive error handling and email notifications.

## Features

- **Payment Initiation**: Create payment requests with Chapa API
- **Payment Verification**: Verify payment status with Chapa API
- **Status Tracking**: Track payment status (pending, completed, failed, cancelled)
- **Email Notifications**: Automated confirmation emails for customers and hosts
- **Error Handling**: Comprehensive error handling and logging
- **Callback Support**: Handle Chapa payment callbacks
- **Transaction Logging**: Store complete transaction details

## Architecture

### Models

#### Payment Model
```python
class Payment(models.Model):
    reference = models.UUIDField(unique=True)  # Unique payment reference
    booking = models.OneToOneField(Booking)    # Associated booking
    amount = models.DecimalField()             # Payment amount
    currency = models.CharField(default='ETB') # Currency
    status = models.CharField()                # Payment status
    chapa_transaction_id = models.CharField()  # Chapa transaction ID
    chapa_payment_url = models.URLField()      # Chapa payment URL
    chapa_response = models.JSONField()        # Full Chapa response
    customer_email = models.EmailField()       # Customer email
    customer_phone = models.CharField()        # Customer phone
    customer_name = models.CharField()         # Customer name
    created_at = models.DateTimeField()        # Creation timestamp
    updated_at = models.DateTimeField()        # Update timestamp
    paid_at = models.DateTimeField()           # Payment completion timestamp
```

### Services

#### ChapaAPIService
Handles all interactions with the Chapa API:

- `initiate_payment(payment_data)`: Initiate payment with Chapa
- `verify_payment(transaction_id)`: Verify payment status
- `get_payment_status(transaction_id)`: Get payment status

### API Endpoints

#### Payment Initiation
```
POST /api/payments/initiate/
```

**Request Body:**
```json
{
    "booking_id": 1,
    "customer_email": "customer@example.com",
    "customer_phone": "+251911234567",
    "customer_name": "John Doe",
    "return_url": "http://localhost:3000/payment-success"
}
```

**Response:**
```json
{
    "message": "Payment initiated successfully",
    "payment": {
        "id": 1,
        "reference": "uuid-reference",
        "amount": "1500.00",
        "currency": "ETB",
        "status": "pending",
        "chapa_payment_url": "https://checkout.chapa.co/checkout/..."
    },
    "payment_url": "https://checkout.chapa.co/checkout/..."
}
```

#### Payment Verification
```
POST /api/payments/{payment_id}/verify/
```

**Response:**
```json
{
    "message": "Payment verification completed",
    "payment": {
        "id": 1,
        "status": "completed",
        "paid_at": "2024-01-15T10:30:00Z"
    },
    "status": "success"
}
```

#### Chapa Callback
```
POST /api/payments/verify/
```

Handles Chapa payment callbacks automatically.

### Celery Tasks

#### Email Notifications
- `send_payment_confirmation_email(payment_id)`: Send payment confirmation to customer
- `send_booking_confirmation_email(booking_id)`: Send booking confirmation to customer
- `send_host_notification_email(booking_id)`: Send notification to host

## Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
# Chapa API Configuration
CHAPA_SECRET_KEY=CHASECK_TEST-gKexO4pAfv7Qv83uYdtmHMqxeIY5HCp8
CHAPA_PUBLIC_KEY=CHAPUBK_TEST-m46Rz796VhhdjUuvtXaXNzlL0fA3SiB2
CHAPA_BASE_URL=https://api.chapa.co/v1
CHAPA_CALLBACK_URL=http://localhost:8000/api/payments/verify/

# Email Configuration
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DEFAULT_FROM_EMAIL=noreply@travelapp.com
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# Celery Configuration
CELERY_BROKER_URL=amqp://localhost
CELERY_RESULT_BACKEND=rpc://
```

### Django Settings

The following settings are configured in `settings.py`:

```python
# Chapa Payment Gateway Configuration
CHAPA_SECRET_KEY = env('CHAPA_SECRET_KEY')
CHAPA_PUBLIC_KEY = env('CHAPA_PUBLIC_KEY')
CHAPA_BASE_URL = env('CHAPA_BASE_URL', default='https://api.chapa.co/v1')
CHAPA_CALLBACK_URL = env('CHAPA_CALLBACK_URL')

# Email Configuration
EMAIL_BACKEND = env('EMAIL_BACKEND')
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL')
EMAIL_HOST = env('EMAIL_HOST')
EMAIL_PORT = env.int('EMAIL_PORT', default=587)
EMAIL_USE_TLS = env.bool('EMAIL_USE_TLS', default=True)
EMAIL_HOST_USER = env('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD')
```

## Installation and Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 3. Create Superuser

```bash
python manage.py createsuperuser
```

### 4. Start Services

#### Django Server
```bash
python manage.py runserver
```

#### Celery Worker
```bash
celery -A alx_travel_app worker --loglevel=info
```

#### Celery Beat (for scheduled tasks)
```bash
celery -A alx_travel_app beat --loglevel=info
```

## Testing

### 1. Run Test Script

```bash
python test_payment_integration.py
```

### 2. Manual API Testing

#### Using curl

**Initiate Payment:**
```bash
curl -X POST http://localhost:8000/api/payments/initiate/ \
  -H "Content-Type: application/json" \
  -d '{
    "booking_id": 1,
    "customer_email": "test@example.com",
    "customer_phone": "+251911234567",
    "customer_name": "Test User",
    "return_url": "http://localhost:3000/payment-success"
  }'
```

**Verify Payment:**
```bash
curl -X POST http://localhost:8000/api/payments/1/verify/ \
  -H "Content-Type: application/json"
```

### 3. Using Django Admin

1. Access the admin panel at `http://localhost:8000/admin/`
2. Navigate to "Payments" section
3. View and manage payment records

## Payment Workflow

### 1. Booking Creation
- User creates a booking
- Booking status is set to "pending"

### 2. Payment Initiation
- User initiates payment for the booking
- Payment record is created with "pending" status
- Chapa payment URL is generated
- User is redirected to Chapa payment page

### 3. Payment Processing
- User completes payment on Chapa
- Chapa sends callback to our system
- Payment status is updated to "completed"
- Booking status is updated to "confirmed"

### 4. Email Notifications
- Payment confirmation email sent to customer
- Booking confirmation email sent to customer
- Host notification email sent to property host

### 5. Payment Verification
- System can verify payment status with Chapa API
- Payment details are logged for audit purposes

## Error Handling

### Common Error Scenarios

1. **Payment Initiation Failure**
   - Invalid booking ID
   - Chapa API errors
   - Network connectivity issues

2. **Payment Verification Failure**
   - Invalid transaction ID
   - Chapa API errors
   - Payment not found

3. **Callback Processing Failure**
   - Invalid callback data
   - Payment not found
   - Database errors

### Error Responses

All API endpoints return consistent error responses:

```json
{
    "error": "Error description",
    "message": "Detailed error message"
}
```

## Logging

The system includes comprehensive logging:

- Payment initiation attempts
- Payment verification results
- Email sending status
- Error conditions
- API interactions

Logs are written to both console and file (`logs/django.log`).

## Security Considerations

1. **API Keys**: Store Chapa API keys in environment variables
2. **HTTPS**: Use HTTPS in production for all API calls
3. **Validation**: Validate all input data
4. **Authentication**: Secure API endpoints with proper authentication
5. **Logging**: Log all payment-related activities for audit

## Production Deployment

### 1. Environment Variables
Set production environment variables securely.

### 2. Database
Use PostgreSQL for production database.

### 3. Celery
Configure Celery with Redis or RabbitMQ for production.

### 4. Email
Configure production email backend (SMTP, SendGrid, etc.).

### 5. Monitoring
Set up monitoring for:
- Payment success rates
- API response times
- Error rates
- Email delivery

## Troubleshooting

### Common Issues

1. **Chapa API Errors**
   - Check API keys
   - Verify network connectivity
   - Check Chapa service status

2. **Email Not Sending**
   - Check email configuration
   - Verify Celery worker is running
   - Check email credentials

3. **Payment Not Updating**
   - Check callback URL configuration
   - Verify database connectivity
   - Check Celery worker status

### Debug Mode

Enable debug logging by setting:
```python
LOGGING['loggers']['alx_travel_app.listings']['level'] = 'DEBUG'
```

## Support

For issues related to:
- Chapa API: Contact Chapa support
- Django/Celery: Check Django and Celery documentation
- Email: Check email service provider documentation

## License

This integration is part of the ALX Travel App project.




