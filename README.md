# ALX Travel App - Background Task Management with Celery

This project implements background task management using Celery with RabbitMQ as the message broker, featuring email notifications for booking confirmations.

## Features

- **Background Task Processing**: Celery handles asynchronous tasks
- **Email Notifications**: Automated email sending for booking confirmations
- **RabbitMQ Integration**: Reliable message broker for task queuing
- **Payment Integration**: Chapa payment gateway with email confirmations
- **Django REST API**: Full CRUD operations for travel bookings

## Prerequisites

- Python 3.8+
- Django 4.2+
- RabbitMQ Server
- Redis (optional, for result backend)

## Installation

### 1. Clone and Setup

```bash
cd /home/victor/Desktop/Airbnb/alx_travel_app_0x03
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirement.txt
```

### 2. Install RabbitMQ

#### Ubuntu/Debian:
```bash
sudo apt update
sudo apt install rabbitmq-server
sudo systemctl start rabbitmq-server
sudo systemctl enable rabbitmq-server
```

#### macOS (with Homebrew):
```bash
brew install rabbitmq
brew services start rabbitmq
```

#### CentOS/RHEL:
```bash
sudo yum install rabbitmq-server
sudo systemctl start rabbitmq-server
sudo systemctl enable rabbitmq-server
```

### 3. Database Setup

```bash
python manage.py migrate
python manage.py createsuperuser
```

### 4. Start Services

#### Terminal 1 - Celery Worker:
```bash
celery -A alx_travel_app worker -l info
```

#### Terminal 2 - Django Server:
```bash
python manage.py runserver
```

#### Terminal 3 - Celery Beat (Optional, for scheduled tasks):
```bash
celery -A alx_travel_app beat -l info
```

## Testing Background Tasks

### 1. Run Test Script

```bash
python test_celery_tasks.py
```

This script will:
- Create test data (users, listings, bookings, payments)
- Test all email tasks both synchronously and asynchronously
- Show task IDs and status for async tasks

### 2. Manual Testing via API

1. **Create a Listing**:
```bash
curl -X POST http://localhost:8000/api/listings/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token YOUR_TOKEN" \
  -d '{
    "title": "Beautiful Apartment",
    "description": "A lovely place to stay",
    "price": 100.00,
    "location": "Test City",
    "property_type": "apartment",
    "bedrooms": 2,
    "bathrooms": 1,
    "max_guests": 4,
    "amenities": "WiFi, Pool"
  }'
```

2. **Create a Booking**:
```bash
curl -X POST http://localhost:8000/api/bookings/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token YOUR_TOKEN" \
  -d '{
    "listing": 1,
    "check_in": "2024-02-01",
    "check_out": "2024-02-05",
    "special_requests": "Late check-in please"
  }'
```

3. **Initiate Payment**:
```bash
curl -X POST http://localhost:8000/api/payments/initiate/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token YOUR_TOKEN" \
  -d '{
    "booking_id": 1,
    "customer_email": "test@example.com",
    "customer_name": "Test User",
    "customer_phone": "+1234567890"
  }'
```

## Email Tasks

The system includes three main email tasks:

### 1. Booking Confirmation Email
- **Task**: `send_booking_confirmation_email`
- **Triggered**: When a booking is created
- **Recipient**: Guest who made the booking
- **Content**: Booking details, check-in/out dates, total price

### 2. Payment Confirmation Email
- **Task**: `send_payment_confirmation_email`
- **Triggered**: When payment is completed
- **Recipient**: Customer who made the payment
- **Content**: Payment details, booking reference, amount paid

### 3. Host Notification Email
- **Task**: `send_host_notification_email`
- **Triggered**: When a new booking is made
- **Recipient**: Property host
- **Content**: Guest details, booking dates, special requests

## Configuration

### Celery Settings (settings.py)

```python
# Celery Configuration
CELERY_BROKER_URL = 'amqp://localhost'
CELERY_RESULT_BACKEND = 'rpc://'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'UTC'
```

### Email Settings (settings.py)

```python
# Email Configuration
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'  # Development
DEFAULT_FROM_EMAIL = 'noreply@travelapp.com'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
```

## Project Structure

```
alx_travel_app_0x03/
├── alx_travel_app/
│   ├── __init__.py          # Celery app initialization
│   ├── celery.py            # Celery configuration
│   ├── settings.py          # Django settings with Celery config
│   ├── urls.py              # URL routing
│   └── listings/
│       ├── models.py        # Booking, Listing, Payment models
│       ├── tasks.py         # Celery email tasks
│       ├── views.py         # API views with task triggering
│       ├── serializers.py   # API serializers
│       └── templates/
│           └── emails/      # Email templates
├── test_celery_tasks.py     # Test script for Celery tasks
├── requirement.txt          # Python dependencies
└── README.md               # This file
```

## API Endpoints

- `GET /api/listings/` - List all properties
- `POST /api/listings/` - Create new property
- `GET /api/bookings/` - List user bookings
- `POST /api/bookings/` - Create new booking
- `POST /api/payments/initiate/` - Initiate payment
- `POST /api/payments/{id}/verify/` - Verify payment

## Troubleshooting

### RabbitMQ Issues
```bash
# Check RabbitMQ status
sudo systemctl status rabbitmq-server

# Check RabbitMQ management
sudo rabbitmq-plugins enable rabbitmq_management
# Access: http://localhost:15672 (guest/guest)
```

### Celery Issues
```bash
# Check Celery worker status
celery -A alx_travel_app inspect active

# Check registered tasks
celery -A alx_travel_app inspect registered

# Purge all tasks
celery -A alx_travel_app purge
```

### Email Issues
- Check email backend configuration in settings.py
- For development, emails are printed to console
- For production, configure SMTP settings

## Development Notes

1. **Email Backend**: Currently set to console backend for development
2. **Task Retry**: Tasks will retry on failure (configurable)
3. **Logging**: All task execution is logged
4. **Error Handling**: Comprehensive error handling in all tasks

## Production Deployment

1. Change email backend to SMTP
2. Configure proper SMTP credentials
3. Set up monitoring for Celery workers
4. Configure RabbitMQ clustering for high availability
5. Set up task result backend (Redis recommended)

## License

This project is part of the ALX Software Engineering program.