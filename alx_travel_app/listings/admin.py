from django.contrib import admin
from .models import Listing, Booking, Review, Payment


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ('title', 'location', 'price', 'property_type', 'is_available', 'created_at')
    list_filter = ('property_type', 'is_available', 'location', 'created_at')
    search_fields = ('title', 'description', 'location')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('guest', 'listing', 'check_in', 'check_out', 'total_price', 'status', 'created_at')
    list_filter = ('status', 'check_in', 'check_out', 'created_at')
    search_fields = ('guest__username', 'listing__title', 'special_requests')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('guest', 'listing', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('guest__username', 'listing__title', 'comment')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('reference', 'booking', 'amount', 'currency', 'status', 'customer_name', 'created_at')
    list_filter = ('status', 'currency', 'created_at', 'paid_at')
    search_fields = ('reference', 'customer_name', 'customer_email', 'chapa_transaction_id')
    readonly_fields = ('reference', 'created_at', 'updated_at', 'paid_at')
    
    fieldsets = (
        ('Payment Information', {
            'fields': ('reference', 'booking', 'amount', 'currency', 'status')
        }),
        ('Customer Information', {
            'fields': ('customer_name', 'customer_email', 'customer_phone')
        }),
        ('Chapa Details', {
            'fields': ('chapa_transaction_id', 'chapa_payment_url', 'chapa_response')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'paid_at')
        })
    )
