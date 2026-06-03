from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.urls import reverse
from django.core.paginator import Paginator
from .models import Cart, CartItem, Order, OrderItem, ReturnRequest
from .notifications import notify_order_placed, notify_order_status, notify_return_updated


def finalize_order(order):
    if order.is_finalized:
        return

    for order_item in order.items.select_related('product'):
        product = order_item.product
        product.stock = max(0, product.stock - order_item.quantity)
        product.save(update_fields=['stock', 'updated_at'])

    cart, _ = Cart.objects.get_or_create(user=order.user)
    cart.items.all().delete()
    order.is_finalized = True
    order.save(update_fields=['is_finalized', 'updated_at'])


@login_required(login_url='login')
def cart_view(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    return render(request, 'products/cart.html', {'cart': cart})


@login_required(login_url='login')
def add_to_cart(request, product_id):
    from products.models import Product
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest'
    product = get_object_or_404(Product, id=product_id)

    if product.stock <= 0 or not product.is_available:
        if is_ajax:
            return JsonResponse({'status': 'error', 'message': f'{product.name} is out of stock.'})
        messages.error(request, f'{product.name} is out of stock.')
        return redirect(request.META.get('HTTP_REFERER', 'all_products'))

    cart, _ = Cart.objects.get_or_create(user=request.user)
    cart_item, item_created = CartItem.objects.get_or_create(cart=cart, product=product)

    if not item_created:
        cart_item.quantity += 1
        cart_item.save()
        msg = f'{product.name} quantity updated in cart.'
    else:
        msg = f'{product.name} added to cart!'

    if is_ajax:
        return JsonResponse({'status': 'success', 'message': msg, 'cart_count': cart.get_total_items()})

    messages.success(request, msg)

    next_url = request.POST.get('next', '').strip()
    if next_url and next_url.startswith('/') and '/cart/add/' not in next_url:
        return redirect(next_url)
    referer = request.META.get('HTTP_REFERER', '')
    if referer and '/cart/add/' not in referer:
        return redirect(referer)
    return redirect('all_products')


@login_required(login_url='login')
def update_cart(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    cart = cart_item.cart
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest'

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'increase':
            cart_item.quantity += 1
            cart_item.save()
        elif action == 'decrease':
            if cart_item.quantity > 1:
                cart_item.quantity -= 1
                cart_item.save()
            else:
                cart_item.delete()
                if is_ajax:
                    return JsonResponse({
                        'status': 'success',
                        'message': 'Item removed',
                        'cart_count': cart.get_total_items(),
                        'cart_total': float(cart.get_total_price()),
                        'item_removed': True,
                    })
                messages.info(request, 'Item removed from cart')
                return redirect('cart')
        elif action == 'remove':
            cart_item.delete()
            if is_ajax:
                return JsonResponse({
                    'status': 'success',
                    'message': 'Item removed',
                    'cart_count': cart.get_total_items(),
                    'cart_total': float(cart.get_total_price()),
                    'item_removed': True,
                })
            messages.info(request, 'Item removed from cart')
            return redirect('cart')

        if is_ajax:
            return JsonResponse({
                'status': 'success',
                'cart_count': cart.get_total_items(),
                'cart_total': float(cart.get_total_price()),
                'item_subtotal': float(cart_item.get_subtotal()),
                'item_quantity': cart_item.quantity,
            })

    return redirect('cart')


@login_required(login_url='login')
def checkout(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)

    if not cart.items.exists():
        messages.warning(request, 'Your cart is empty.')
        return redirect('cart')

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()
        city = request.POST.get('city', '').strip()
        state = request.POST.get('state', 'Other').strip()
        pincode = request.POST.get('pincode', '').strip()
        payment_method = request.POST.get('payment_method', 'cod')

        if not all([full_name, phone, address, city, pincode]):
            messages.error(request, 'Please fill in all required delivery fields.')
            return redirect('checkout')

        subtotal = cart.get_total_price()
        delivery_fee = 0 if subtotal >= 499 else 49
        total = subtotal + delivery_fee

        order = Order.objects.create(
            user=request.user,
            total_price=total,
            shipping_address=address,
            shipping_city=city,
            shipping_state=state,
            shipping_pincode=pincode,
            phone_number=phone,
            payment_method=payment_method,
            payment_status='pending',
        )

        for cart_item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=cart_item.product,
                quantity=cart_item.quantity,
                price=cart_item.product.price,
            )

        if payment_method == 'cod':
            finalize_order(order)
            messages.success(request, f'Order #{order.id} placed successfully!')
            return redirect('order_success', order_id=order.id)

        messages.info(request, 'Proceed to payment to complete your order.')
        return redirect(f"{reverse('payment')}?order_id={order.id}")

    return render(request, 'products/checkout.html', {'cart': cart})


@login_required(login_url='login')
def payment(request):
    from django.conf import settings as conf
    order_id = request.POST.get('order_id') or request.GET.get('order_id')
    if not order_id:
        messages.error(request, 'Payment session not found.')
        return redirect('checkout')

    order = get_object_or_404(Order, id=order_id, user=request.user)
    if order.payment_method == 'cod':
        return redirect('order_success', order_id=order.id)

    # ── Razorpay callback (POST after successful payment) ────────────
    if request.method == 'POST' and request.POST.get('razorpay_payment_id'):
        import razorpay
        payment_id = request.POST.get('razorpay_payment_id', '')
        rz_order_id = request.POST.get('razorpay_order_id', '')
        signature = request.POST.get('razorpay_signature', '')
        client = razorpay.Client(auth=(conf.RAZORPAY_KEY_ID, conf.RAZORPAY_KEY_SECRET))
        try:
            client.utility.verify_payment_signature({
                'razorpay_order_id': rz_order_id,
                'razorpay_payment_id': payment_id,
                'razorpay_signature': signature,
            })
            order.payment_status = 'completed'
            order.transaction_id = payment_id
            order.save(update_fields=['payment_status', 'transaction_id', 'updated_at'])
            finalize_order(order)
            messages.success(request, f'Payment successful for Order #{order.id}!')
            return redirect('order_success', order_id=order.id)
        except Exception:
            messages.error(request, 'Payment verification failed. Please try again or contact support.')
            return redirect(f"{reverse('payment')}?order_id={order.id}")

    # ── GET: create a Razorpay order and render payment page ─────────
    razorpay_order_id = None
    amount_paise = int(order.total_price * 100)
    if conf.RAZORPAY_KEY_ID and conf.RAZORPAY_KEY_SECRET:
        import razorpay
        client = razorpay.Client(auth=(conf.RAZORPAY_KEY_ID, conf.RAZORPAY_KEY_SECRET))
        rz_order = client.order.create({
            'amount': amount_paise,
            'currency': 'INR',
            'receipt': f'order_{order.id}',
            'payment_capture': 1,
        })
        razorpay_order_id = rz_order['id']

    context = {
        'order': order,
        'razorpay_order_id': razorpay_order_id,
        'razorpay_key_id': conf.RAZORPAY_KEY_ID,
        'amount_paise': amount_paise,
    }
    return render(request, 'products/payment.html', context)


@login_required(login_url='login')
def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    notify_order_placed(order)
    return render(request, 'products/order_success.html', {'order': order})


@login_required(login_url='login')
def order_history(request):
    orders = Order.objects.filter(user=request.user)
    paginator = Paginator(orders, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'products/order_history.html', {
        'orders': page_obj.object_list,
        'page_obj': page_obj,
    })


@login_required(login_url='login')
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'cancel' and order.status in ('pending', 'approved'):
            order.status = 'cancelled'
            order.save()
            messages.success(request, f'Order #{order.id} has been cancelled.')
            return redirect('order_history')
    return render(request, 'products/order_detail.html', {'order': order})


@login_required(login_url='login')
def request_return(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    if order.status != 'delivered':
        messages.error(request, 'Return requests can only be made for delivered orders.')
        return redirect('order_detail', order_id=order_id)
    if hasattr(order, 'return_request'):
        messages.info(request, 'A return request already exists for this order.')
        return redirect('order_detail', order_id=order_id)
    if request.method == 'POST':
        reason = request.POST.get('reason', '').strip()
        if not reason:
            messages.error(request, 'Please provide a reason for the return.')
        else:
            ReturnRequest.objects.create(order=order, reason=reason)
            messages.success(request, 'Return request submitted. We will review it shortly.')
            return redirect('order_detail', order_id=order_id)
    return render(request, 'products/return_request.html', {'order': order})


@login_required(login_url='login')
def my_returns(request):
    returns = ReturnRequest.objects.filter(order__user=request.user).order_by('-created_at')
    return render(request, 'products/my_returns.html', {'returns': returns})


@login_required(login_url='login')
def owner_returns(request):
    if not request.user.is_staff:
        messages.error(request, 'Access denied.')
        return redirect('home')
    returns = ReturnRequest.objects.all().order_by('-created_at')
    return render(request, 'products/owner_returns.html', {'returns': returns})


@login_required(login_url='login')
def update_return(request, return_id):
    if not request.user.is_staff:
        messages.error(request, 'Access denied.')
        return redirect('home')
    return_req = get_object_or_404(ReturnRequest, id=return_id)
    if request.method == 'POST':
        status = request.POST.get('status', '')
        owner_note = request.POST.get('owner_note', '').strip()
        if status in ('pending', 'approved', 'rejected'):
            return_req.status = status
            return_req.owner_note = owner_note
            return_req.save()
            messages.success(request, f'Return request #{return_req.id} updated.')
            notify_return_updated(return_req)
    return redirect('owner_returns')


@login_required(login_url='login')
def profile_view(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()

        if email and User.objects.exclude(id=request.user.id).filter(email=email).exists():
            messages.error(request, 'This email is already used by another account.')
            return redirect('profile')

        request.user.first_name = first_name
        request.user.last_name = last_name
        request.user.email = email
        request.user.save()
        messages.success(request, 'Profile updated successfully.')
        return redirect('profile')

    return render(request, 'products/profile.html')


# ── Owner / Staff – Order Management ──────────────────────────────

@login_required(login_url='login')
def owner_orders(request):
    if not request.user.is_staff:
        messages.error(request, 'Access denied.')
        return redirect('home')

    status_filter = request.GET.get('status', '')
    orders = Order.objects.all().order_by('-created_at')
    if status_filter:
        orders = orders.filter(status=status_filter)

    paginator = Paginator(orders, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'products/owner_orders.html', {
        'orders': page_obj.object_list,
        'page_obj': page_obj,
        'status_filter': status_filter,
        'status_choices': Order.STATUS_CHOICES,
    })


@login_required(login_url='login')
def owner_order_detail(request, order_id):
    if not request.user.is_staff:
        messages.error(request, 'Access denied.')
        return redirect('home')

    order = get_object_or_404(Order, id=order_id)
    return render(request, 'products/owner_order_detail.html', {'order': order})


@login_required(login_url='login')
def update_order_status(request, order_id):
    if not request.user.is_staff:
        messages.error(request, 'Access denied.')
        return redirect('home')

    order = get_object_or_404(Order, id=order_id)

    if request.method == 'POST':
        from django.utils import timezone
        new_status = request.POST.get('status')
        owner_note = request.POST.get('owner_note', '')
        valid_statuses = [s[0] for s in Order.STATUS_CHOICES]

        if new_status in valid_statuses:
            old_status = order.status
            order.status = new_status
            order.owner_note = owner_note
            if new_status == 'approved' and old_status == 'pending':
                order.approved_by = request.user
                order.approved_at = timezone.now()
            order.save()
            messages.success(request, f'Order #{order.id} status updated to "{order.get_status_display()}".')
            notify_order_status(order, owner_note)
        else:
            messages.error(request, 'Invalid status.')

    return redirect('owner_order_detail', order_id=order_id)
