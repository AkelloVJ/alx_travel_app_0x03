from django.shortcuts import render
from django.utils import timezone
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import IsAuthenticatedOrReadOnly, IsAuthenticated, AllowAny
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q
from django.db import transaction
from .models import Listing, Booking, Review, Payment
from .serializers import (
    ListingSerializer, BookingSerializer, BookingCreateSerializer, ReviewSerializer,
    PaymentSerializer, PaymentInitiationSerializer, PaymentVerificationSerializer
)
from .services import ChapaAPIService
from .tasks import send_payment_confirmation_email, send_booking_confirmation_email, send_host_notification_email
import logging

logger = logging.getLogger(__name__)


# Create your views here.


class ListingViewSet(viewsets.ModelViewSet):
    """
    A viewset for viewing and editing listing instances.
    Provides full CRUD operations for property listings.
    """
    queryset = Listing.objects.all()
    serializer_class = ListingSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['property_type', 'is_available', 'bedrooms', 'bathrooms', 'host']
    search_fields = ['title', 'description', 'location', 'amenities']
    ordering_fields = ['price', 'created_at', 'updated_at', 'average_rating']
    ordering = ['-created_at']

    def perform_create(self, serializer):
        """Set the host to the current user when creating a listing."""
        serializer.save(host=self.request.user)

    @action(detail=True, methods=['get'])
    def bookings(self, request, pk=None):
        """Get all bookings for a specific listing."""
        listing = self.get_object()
        bookings = listing.bookings.all()
        serializer = BookingSerializer(bookings, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def reviews(self, request, pk=None):
        """Get all reviews for a specific listing."""
        listing = self.get_object()
        reviews = listing.reviews.all()
        serializer = ReviewSerializer(reviews, many=True)
        return Response(serializer.data)


class BookingViewSet(viewsets.ModelViewSet):
    """
    A viewset for viewing and editing booking instances.
    Provides full CRUD operations for property bookings.
    """
    queryset = Booking.objects.all()
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'guest', 'listing', 'check_in', 'check_out']
    search_fields = ['listing__title', 'listing__location', 'special_requests']
    ordering_fields = ['check_in', 'check_out', 'total_price', 'created_at']
    ordering = ['-created_at']

    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'create':
            return BookingCreateSerializer
        return BookingSerializer

    def perform_create(self, serializer):
        """Set the guest to the current user when creating a booking."""
        serializer.save(guest=self.request.user)

    def get_queryset(self):
        """Filter bookings based on user permissions."""
        queryset = super().get_queryset()
        if self.request.user.is_authenticated:
            # Users can see their own bookings and bookings for their listings
            return queryset.filter(
                Q(guest=self.request.user) | 
                Q(listing__host=self.request.user)
            )
        return queryset.none()

    @action(detail=True, methods=['patch'])
    def confirm(self, request, pk=None):
        """Confirm a booking (host only)."""
        booking = self.get_object()
        if booking.listing.host != request.user:
            return Response(
                {'error': 'Only the listing host can confirm bookings.'},
                status=status.HTTP_403_FORBIDDEN
            )
        booking.status = 'confirmed'
        booking.save()
        serializer = BookingSerializer(booking)
        return Response(serializer.data)

    @action(detail=True, methods=['patch'])
    def cancel(self, request, pk=None):
        """Cancel a booking."""
        booking = self.get_object()
        if booking.guest != request.user and booking.listing.host != request.user:
            return Response(
                {'error': 'Only the guest or host can cancel bookings.'},
                status=status.HTTP_403_FORBIDDEN
            )
        booking.status = 'cancelled'
        booking.save()
        serializer = BookingSerializer(booking)
        return Response(serializer.data)


class ReviewViewSet(viewsets.ModelViewSet):
    """
    A viewset for viewing and editing review instances.
    Provides full CRUD operations for property reviews.
    """
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['listing', 'guest', 'rating']
    search_fields = ['comment', 'listing__title']
    ordering_fields = ['rating', 'created_at']
    ordering = ['-created_at']

    def perform_create(self, serializer):
        """Set the guest to the current user when creating a review."""
        serializer.save(guest=self.request.user)

    def get_queryset(self):
        """Filter reviews based on user permissions."""
        queryset = super().get_queryset()
        if self.request.user.is_authenticated:
            # Users can see reviews for their listings or their own reviews
            return queryset.filter(
                Q(listing__host=self.request.user) | 
                Q(guest=self.request.user)
            )
        return queryset.none()


class PaymentViewSet(viewsets.ModelViewSet):
    """
    A viewset for viewing and managing payment instances.
    Provides full CRUD operations for payments.
    """
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'currency', 'customer_email']
    search_fields = ['reference', 'customer_name', 'customer_email']
    ordering_fields = ['created_at', 'updated_at', 'amount']
    ordering = ['-created_at']

    def get_queryset(self):
        """Filter payments based on user permissions."""
        queryset = super().get_queryset()
        if self.request.user.is_authenticated:
            # Users can see payments for their own bookings
            return queryset.filter(booking__guest=self.request.user)
        return queryset.none()

    @action(detail=False, methods=['post'])
    def initiate(self, request):
        """Initiate payment with Chapa API."""
        serializer = PaymentInitiationSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            try:
                booking = Booking.objects.get(id=serializer.validated_data['booking_id'])
                
                # Check if payment already exists for this booking
                if hasattr(booking, 'payment'):
                    return Response({
                        'error': 'Payment already exists for this booking',
                        'payment': PaymentSerializer(booking.payment).data
                    }, status=status.HTTP_400_BAD_REQUEST)
                
                # Create payment record
                payment_data = {
                    'booking': booking,
                    'amount': booking.total_price,
                    'customer_email': serializer.validated_data['customer_email'],
                    'customer_phone': serializer.validated_data.get('customer_phone', ''),
                    'customer_name': serializer.validated_data['customer_name'],
                }
                
                payment = Payment.objects.create(**payment_data)
                
                # Prepare data for Chapa API
                chapa_data = {
                    'amount': float(booking.total_price),
                    'currency': 'ETB',
                    'reference': str(payment.reference),
                    'customer_email': payment.customer_email,
                    'customer_phone': payment.customer_phone,
                    'customer_name': payment.customer_name,
                    'booking_title': booking.listing.title,
                    'return_url': serializer.validated_data.get('return_url', '')
                }
                
                # Initialize Chapa API service
                chapa_service = ChapaAPIService()
                result = chapa_service.initiate_payment(chapa_data)
                
                if result['success']:
                    # Update payment with Chapa response
                    payment.chapa_transaction_id = result['transaction_id']
                    payment.chapa_payment_url = result['payment_url']
                    payment.chapa_response = result['data']
                    payment.save()
                    
                    logger.info(f"Payment initiated successfully for booking {booking.id}")
                    
                    return Response({
                        'message': 'Payment initiated successfully',
                        'payment': PaymentSerializer(payment).data,
                        'payment_url': result['payment_url']
                    }, status=status.HTTP_201_CREATED)
                else:
                    # Update payment status to failed
                    payment.status = 'failed'
                    payment.chapa_response = result
                    payment.save()
                    
                    logger.error(f"Payment initiation failed for booking {booking.id}: {result['message']}")
                    
                    return Response({
                        'error': 'Payment initiation failed',
                        'message': result['message'],
                        'payment': PaymentSerializer(payment).data
                    }, status=status.HTTP_400_BAD_REQUEST)
                    
            except Booking.DoesNotExist:
                return Response({
                    'error': 'Booking not found'
                }, status=status.HTTP_404_NOT_FOUND)
            except Exception as e:
                logger.error(f"Unexpected error during payment initiation: {str(e)}")
                return Response({
                    'error': 'An unexpected error occurred',
                    'message': str(e)
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def verify(self, request, pk=None):
        """Verify payment status with Chapa API."""
        payment = self.get_object()
        
        if not payment.chapa_transaction_id:
            return Response({
                'error': 'No transaction ID found for this payment'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            chapa_service = ChapaAPIService()
            result = chapa_service.verify_payment(payment.chapa_transaction_id)
            
            if result['success']:
                # Update payment status based on Chapa response
                chapa_status = result['status']
                
                if chapa_status == 'success':
                    payment.status = 'completed'
                    payment.paid_at = timezone.now()
                    payment.booking.status = 'confirmed'
                    payment.booking.save()
                    
                    # Send confirmation emails
                    send_payment_confirmation_email.delay(payment.id)
                    send_booking_confirmation_email.delay(payment.booking.id)
                    send_host_notification_email.delay(payment.booking.id)
                    
                    logger.info(f"Payment verified successfully for payment {payment.id}")
                    
                elif chapa_status == 'failed':
                    payment.status = 'failed'
                    logger.warning(f"Payment failed for payment {payment.id}")
                else:
                    logger.info(f"Payment status: {chapa_status} for payment {payment.id}")
                
                # Update payment with latest response
                payment.chapa_response = result['data']
                payment.save()
                
                return Response({
                    'message': 'Payment verification completed',
                    'payment': PaymentSerializer(payment).data,
                    'status': chapa_status
                }, status=status.HTTP_200_OK)
            else:
                logger.error(f"Payment verification failed for payment {payment.id}: {result['message']}")
                return Response({
                    'error': 'Payment verification failed',
                    'message': result['message']
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            logger.error(f"Unexpected error during payment verification: {str(e)}")
            return Response({
                'error': 'An unexpected error occurred',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def chapa_callback(request):
    """Handle Chapa payment callback."""
    try:
        transaction_id = request.data.get('tx_ref')
        status = request.data.get('status')
        
        if not transaction_id:
            return Response({'error': 'Transaction ID not provided'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            payment = Payment.objects.get(reference=transaction_id)
        except Payment.DoesNotExist:
            return Response({'error': 'Payment not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Update payment status based on callback
        if status == 'success':
            payment.status = 'completed'
            payment.paid_at = timezone.now()
            payment.booking.status = 'confirmed'
            payment.booking.save()
            
            # Send confirmation emails
            send_payment_confirmation_email.delay(payment.id)
            send_booking_confirmation_email.delay(payment.booking.id)
            send_host_notification_email.delay(payment.booking.id)
            
        elif status == 'failed':
            payment.status = 'failed'
        
        payment.chapa_response = request.data
        payment.save()
        
        logger.info(f"Payment callback processed for payment {payment.id} with status {status}")
        
        return Response({'message': 'Callback processed successfully'}, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error processing Chapa callback: {str(e)}")
        return Response({'error': 'Callback processing failed'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
