#!/bin/bash

# Setup script for Chapa Payment Gateway Integration
echo "Setting up Chapa Payment Gateway Integration..."

# Create logs directory
mkdir -p logs

# Install dependencies
echo "Installing dependencies..."
pip install -r requirement.txt

# Run migrations
echo "Running migrations..."
python manage.py makemigrations
python manage.py migrate

# Create superuser (optional)
echo "Creating superuser (optional)..."
echo "You can create a superuser by running: python manage.py createsuperuser"

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file..."
    cat > .env << EOF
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
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=

# Celery Configuration
CELERY_BROKER_URL=amqp://localhost
CELERY_RESULT_BACKEND=rpc://

# Django Configuration
SECRET_KEY=django-insecure-nxauc(iz8om_=*&_(h#4dh712x_v@(qv&-8h^e*g&qf6vaw!=h
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
EOF
    echo "Created .env file with default values. Please update with your actual credentials."
fi

# Run test script
echo "Running payment integration test..."
python test_payment_integration.py

echo "Setup completed!"
echo ""
echo "To start the application:"
echo "1. Start Django server: python manage.py runserver"
echo "2. Start Celery worker: celery -A alx_travel_app worker --loglevel=info"
echo "3. Access admin panel: http://localhost:8000/admin/"
echo "4. View API documentation: http://localhost:8000/swagger/"
echo ""
echo "For testing payments:"
echo "1. Create a booking through the API"
echo "2. Initiate payment using the payment endpoint"
echo "3. Complete payment on Chapa checkout page"
echo "4. Verify payment status"




