from django.http import JsonResponse, HttpResponse, FileResponse, HttpResponseBadRequest

from django.shortcuts import get_object_or_404, redirect, render
from django.conf import settings
from .models import Product, PayPalOrder, RazorpayOrder
import paypalrestsdk
from django.http import FileResponse
from reportlab.pdfgen import canvas
from .models import PayPalOrder
import io
import razorpay
from django.views.decorators.csrf import csrf_exempt
from reportlab.pdfgen import canvas
from io import BytesIO

# Configure PayPal SDK
paypalrestsdk.configure({
    "mode": "sandbox",  # change to "live" when deploying
    "client_id": settings.PAYPAL_CLIENT_ID,
    "client_secret": settings.PAYPAL_CLIENT_SECRET,
})


def create_paypal_payment(request, product_id):
    product = Product.objects.get(id=product_id)

    # Create order in DB
    order = PayPalOrder.objects.create(
        product=product,
        amount=product.price,
        status="created"
    )

    # Create payment object
    payment = paypalrestsdk.Payment({
        "intent": "sale",
        "payer": {"payment_method": "paypal"},
        "redirect_urls": {
            "return_url": f"http://localhost:8000/shop/paypal-success/?order_id={order.id}",
             "cancel_url": f"http://localhost:8000/shop/paypal-cancel/?order_id={order.id}",

        },
        "transactions": [{
            "item_list": {
                "items": [{
                    "name": product.name,
                    "sku": f"sku_{product.id}",
                    "price": f"{product.price:.2f}",
                    "currency": "USD",
                    "quantity": 1
                }]
            },
            "amount": {
                "total": f"{product.price:.2f}",
                "currency": "USD"
            },
            "description": f"Payment for {product.name}"
        }]
    })

    if payment.create():
        order.payment_id = payment.id
        order.save()

        # Redirect user to PayPal approval page
        for link in payment.links:
            if link.rel == "approval_url":
                return redirect(link.href)
        return HttpResponse("No approval URL found.")
    else:
        return JsonResponse({"error": payment.error})

def paypal_success(request):
    payment_id = request.GET.get("paymentId")
    payer_id = request.GET.get("PayerID")
    order_id = request.GET.get("order_id")

    order = PayPalOrder.objects.get(id=order_id)
    payment = paypalrestsdk.Payment.find(payment_id)

    if payment.execute({"payer_id": payer_id}):
        order.status = "paid"
        order.payer_id = payer_id
        order.save()
        return render(request, "shop/paypal_success.html", {"order": order})
    else:
        order.status = "failed"
        order.save()
        return HttpResponse("Payment failed ❌")


def paypal_cancel(request):
    order_id = request.GET.get("order_id")
    order = PayPalOrder.objects.get(id=order_id)
    order.status = "cancelled"
    order.save()
    return HttpResponse("Payment cancelled ❌")



def paypal_payment_page(request):
    products = Product.objects.all()
    return render(request, "shop/paypal_payment.html", {"products": products})



def paypal_receipt(request, order_id):
    order = PayPalOrder.objects.get(id=order_id)

    # Create PDF in memory
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer)
    c.drawString(100, 750, f"Receipt for {order.product.name}")
    c.drawString(100, 730, f"Amount: {order.amount} USD")
    c.drawString(100, 710, f"Status: {order.status}")
    c.drawString(100, 690, f"Payment ID: {order.payment_id}")
    c.drawString(100, 670, f"Payer ID: {order.payer_id}")
    c.save()

    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename=f"receipt_{order.id}.pdf")















razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


def checkout_page(request):
    products = Product.objects.all()
    return render(request, "checkout.html", {"products": products})

def create_razorpay_order(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    order_amount = int(product.price * 100)  # amount in paisa
    order_currency = "INR"
    
    # Create Razorpay order via API
    order = razorpay_client.order.create(dict(
        amount=order_amount, 
        currency=order_currency, 
        payment_capture="1"
    ))

    # Save Razorpay order in the correct model
    razorpay_order = RazorpayOrder.objects.create(
        product=product,
        amount=product.price,
        status="created",
        razorpay_order_id=order["id"]
    )

    return render(request, "shop/razorpay_checkout.html", {
        "product": product,
        "order": order,  # API response from Razorpay
        "razorpay_key": settings.RAZORPAY_KEY_ID,
    })

@csrf_exempt
def razorpay_success(request):
    if request.method == "POST":
        payment_id = request.POST.get("razorpay_payment_id")
        order_id = request.POST.get("razorpay_order_id")
        signature = request.POST.get("razorpay_signature")
    else:  # handle GET
        payment_id = request.GET.get("razorpay_payment_id")
        order_id = request.GET.get("razorpay_order_id")
        signature = request.GET.get("razorpay_signature")

    if payment_id and order_id and signature:
        try:
            # Verify signature
            razorpay_client.utility.verify_payment_signature({
                "razorpay_order_id": order_id,
                "razorpay_payment_id": payment_id,
                "razorpay_signature": signature
            })

            # Fetch local Razorpay order
            order = RazorpayOrder.objects.get(razorpay_order_id=order_id)
            order.status = "paid"
            order.razorpay_payment_id = payment_id
            order.save()

            return render(request, "shop/razorpay_success.html", {"order": order})

        except Exception as e:
            return render(request, "shop/razorpay_failed.html", {"error": str(e)})

    return render(request, "shop/razorpay_failed.html", {"error": "Invalid request"})


def razorpay_receipt(request, order_id):
    order = get_object_or_404(PayPalOrder, id=order_id)

    buffer = BytesIO()
    p = canvas.Canvas(buffer)
    p.drawString(100, 800, "Razorpay Payment Receipt")
    p.drawString(100, 780, f"Order ID: {order.id}")
    p.drawString(100, 760, f"Product: {order.product.name}")
    p.drawString(100, 740, f"Amount Paid: {order.amount}")
    p.drawString(100, 720, f"Status: {order.status}")
    p.showPage()
    p.save()

    buffer.seek(0)
    return HttpResponse(buffer, content_type="application/pdf")