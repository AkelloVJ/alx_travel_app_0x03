"""
Chapa API service for handling payment initiation and verification.
"""
import requests
import logging
from decimal import Decimal
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


class ChapaAPIService:
    """Service class for interacting with Chapa Payment Gateway API."""
    
    def __init__(self):
        self.secret_key = getattr(settings, 'CHAPA_SECRET_KEY', None)
        self.public_key = getattr(settings, 'CHAPA_PUBLIC_KEY', None)
        self.base_url = getattr(settings, 'CHAPA_BASE_URL', 'https://api.chapa.co/v1')
        self.callback_url = getattr(settings, 'CHAPA_CALLBACK_URL', 'http://localhost:8000/api/payments/verify/')
        
        if not self.secret_key:
            raise ValueError("CHAPA_SECRET_KEY is required")
    
    def _get_headers(self):
        """Get headers for Chapa API requests."""
        return {
            'Authorization': f'Bearer {self.secret_key}',
            'Content-Type': 'application/json',
        }
    
    def initiate_payment(self, payment_data):
        """
        Initiate payment with Chapa API.
        
        Args:
            payment_data (dict): Payment information including amount, currency, etc.
            
        Returns:
            dict: Response from Chapa API
        """
        url = f"{self.base_url}/transaction/initialize"
        
        payload = {
            "amount": str(payment_data['amount']),
            "currency": payment_data.get('currency', 'ETB'),
            "email": payment_data['customer_email'],
            "first_name": payment_data['customer_name'].split()[0] if payment_data['customer_name'] else "Customer",
            "last_name": payment_data['customer_name'].split()[-1] if len(payment_data['customer_name'].split()) > 1 else "",
            "phone_number": payment_data.get('customer_phone', ''),
            "tx_ref": str(payment_data['reference']),
            "callback_url": self.callback_url,
            "return_url": payment_data.get('return_url', 'http://localhost:3000/payment-success'),
            "customization": {
                "title": "Travel Booking Payment",
                "description": f"Payment for booking: {payment_data.get('booking_title', 'Travel Booking')}"
            }
        }
        
        try:
            response = requests.post(url, json=payload, headers=self._get_headers(), timeout=30)
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Payment initiated successfully for reference: {payment_data['reference']}")
            return {
                'success': True,
                'data': data,
                'payment_url': data.get('data', {}).get('checkout_url'),
                'transaction_id': data.get('data', {}).get('reference')
            }
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error initiating payment: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to initiate payment with Chapa'
            }
        except Exception as e:
            logger.error(f"Unexpected error initiating payment: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'message': 'An unexpected error occurred'
            }
    
    def verify_payment(self, transaction_id):
        """
        Verify payment status with Chapa API.
        
        Args:
            transaction_id (str): Transaction ID from Chapa
            
        Returns:
            dict: Payment verification response
        """
        url = f"{self.base_url}/transaction/verify/{transaction_id}"
        
        try:
            response = requests.get(url, headers=self._get_headers(), timeout=30)
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Payment verified for transaction: {transaction_id}")
            
            return {
                'success': True,
                'data': data,
                'status': data.get('data', {}).get('status', 'unknown'),
                'amount': data.get('data', {}).get('amount'),
                'currency': data.get('data', {}).get('currency'),
                'created_at': data.get('data', {}).get('created_at')
            }
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error verifying payment: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to verify payment with Chapa'
            }
        except Exception as e:
            logger.error(f"Unexpected error verifying payment: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'message': 'An unexpected error occurred during verification'
            }
    
    def get_payment_status(self, transaction_id):
        """
        Get payment status from Chapa API.
        
        Args:
            transaction_id (str): Transaction ID from Chapa
            
        Returns:
            dict: Payment status response
        """
        url = f"{self.base_url}/transaction/status/{transaction_id}"
        
        try:
            response = requests.get(url, headers=self._get_headers(), timeout=30)
            response.raise_for_status()
            
            data = response.json()
            return {
                'success': True,
                'data': data,
                'status': data.get('data', {}).get('status', 'unknown')
            }
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error getting payment status: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to get payment status from Chapa'
            }
        except Exception as e:
            logger.error(f"Unexpected error getting payment status: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'message': 'An unexpected error occurred'
            }




