from django.urls import path
from . import views

urlpatterns = [
    path("create-paypal-payment/<int:product_id>/", views.create_paypal_payment, name="create_paypal_payment"),
    path("paypal-success/", views.paypal_success, name="paypal_success"),
    path("paypal-cancel/", views.paypal_cancel, name="paypal_cancel"),
    path("paypal-test/", views.paypal_payment_page, name="paypal_test"),  # <--- this line
    path('paypal-receipt/<int:order_id>/', views.paypal_receipt, name='paypal_receipt'),
    
    
    
    
    
   
    # Razorpay URLs
    path("create-razorpay-order/<int:product_id>/", views.create_razorpay_order, name="create_razorpay_order"),
    path("razorpay-success/", views.razorpay_success, name="payment_success"),
    path("razorpay-receipt/<int:order_id>/", views.razorpay_receipt, name="razorpay_receipt"),

    # Checkout Page
    path("checkout/", views.checkout_page, name="checkout_page"),
]
