from django.contrib import admin
from .models import Product, PayPalOrder,RazorpayOrder

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "price")  # show these in the admin list
    search_fields = ("name",)              # search by name
    list_filter = ("price",)               # filter sidebar by price

@admin.register(PayPalOrder)
class PayPalOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "payment_id", "status", "amount", "created_at")
    search_fields = ("payment_id", "status")
    list_filter = ("status", "created_at")





@admin.register(RazorpayOrder)
class RazorpayOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "razorpay_order_id", "razorpay_payment_id", "status", "amount", "created_at")
    search_fields = ("razorpay_order_id", "razorpay_payment_id", "status")
    list_filter = ("status", "created_at")