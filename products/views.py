from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.urls import reverse
from django.core.paginator import Paginator
from django.core.files.base import ContentFile
from django.utils.text import slugify
from .models import Category, Product, Cart, CartItem, Order, OrderItem
import random, string
import urllib.request
from urllib.parse import urlparse

# Create your views here.

NON_GROCERY_KEYWORDS = (
    'milk', 'dairy', 'egg', 'vegetable', 'veg', 'fruit', 'juice', 'fresh'
)


def grocery_products_queryset():
    products = Product.objects.filter(is_available=True)
    for keyword in NON_GROCERY_KEYWORDS:
        products = products.exclude(name__icontains=keyword).exclude(category__name__icontains=keyword)
    return products


def grocery_categories_queryset():
    categories = Category.objects.all()
    for keyword in NON_GROCERY_KEYWORDS:
        categories = categories.exclude(name__icontains=keyword)
    return categories


def download_image_from_url(image_url, fallback_name):
    if not image_url:
        return None, None
    try:
        parsed = urlparse(image_url.strip())
        if parsed.scheme not in ('http', 'https'):
            return None, 'Image URL must start with http:// or https://'

        req = urllib.request.Request(
            image_url,
            headers={'User-Agent': 'Mozilla/5.0 (compatible; AmbikaKiranaBot/1.0)'}
        )
        with urllib.request.urlopen(req, timeout=15) as response:
            content_type = response.headers.get('Content-Type', '')
            if not content_type.startswith('image/'):
                return None, 'URL did not return an image.'
            image_bytes = response.read()

        ext = content_type.split('/')[-1].split(';')[0].strip().lower() or 'jpg'
        if ext == 'jpeg':
            ext = 'jpg'
        if ext not in ('jpg', 'png', 'webp', 'gif', 'svg+xml'):
            ext = 'jpg'
        if ext == 'svg+xml':
            ext = 'svg'

        filename = f"{slugify(fallback_name) or 'product'}_url.{ext}"
        return ContentFile(image_bytes, name=filename), None
    except Exception:
        return None, 'Unable to download image from URL. Please check the link.'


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

def home_view(request):
    categories = grocery_categories_queryset()
    featured_products = grocery_products_queryset().order_by('-created_at')[:8]
    context = {
        'categories': categories,
        'featured_products': featured_products,
    }
    return render(request, 'products/home.html', context)


def products_by_category(request, category_id):
    category = get_object_or_404(grocery_categories_queryset(), id=category_id)
    products = grocery_products_queryset().filter(category=category)
    paginator = Paginator(products, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    categories = grocery_categories_queryset()
    context = {
        'category': category,
        'products': page_obj.object_list,
        'page_obj': page_obj,
        'categories': categories,
    }
    return render(request, 'products/product_list.html', context)


def all_products(request):
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('cat', '')
    sort = request.GET.get('sort', '')

    sort_map = {'price_asc': 'price', 'price_desc': '-price', 'name': 'name'}
    products = grocery_products_queryset().order_by(sort_map.get(sort, '-created_at'))

    if query:
        products = products.filter(name__icontains=query)
    if category_id:
        products = products.filter(category_id=category_id)

    category = None
    if category_id:
        try:
            category = Category.objects.get(id=category_id)
        except Category.DoesNotExist:
            pass

    paginator = Paginator(products, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'products': page_obj.object_list,
        'page_obj': page_obj,
        'query': query,
        'category': category,
        'sort': sort,
    }
    return render(request, 'products/product_list.html', context)


def product_detail(request, product_id):
    product = get_object_or_404(grocery_products_queryset(), id=product_id)
    context = {
        'product': product,
    }
    return render(request, 'products/product_detail.html', context)


@login_required(login_url='login')
def add_to_cart(request, product_id):
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest'
    product = get_object_or_404(Product, id=product_id)

    if product.stock <= 0 or not product.is_available:
        if is_ajax:
            return JsonResponse({'status': 'error', 'message': f'{product.name} is out of stock.'})
        messages.error(request, f'{product.name} is out of stock.')
        return redirect(request.META.get('HTTP_REFERER', 'all_products'))

    # Get or create cart for user
    cart, created = Cart.objects.get_or_create(user=request.user)

    # Check if product already in cart
    cart_item, item_created = CartItem.objects.get_or_create(
        cart=cart,
        product=product
    )

    if not item_created:
        cart_item.quantity += 1
        cart_item.save()
        msg = f'{product.name} quantity updated in cart.'
    else:
        msg = f'{product.name} added to cart!'

    if is_ajax:
        return JsonResponse({'status': 'success', 'message': msg, 'cart_count': cart.get_total_items()})
    
    messages.success(request, msg)

    # Redirect back: use 'next' POST param, or HTTP_REFERER, or default
    next_url = request.POST.get('next', '').strip()
    if next_url and next_url.startswith('/') and '/cart/add/' not in next_url:
        return redirect(next_url)
    referer = request.META.get('HTTP_REFERER', '')
    if referer and '/cart/add/' not in referer:
        return redirect(referer)
    return redirect('all_products')


@login_required(login_url='login')
def cart_view(request):
    cart, created = Cart.objects.get_or_create(user=request.user)
    context = {
        'cart': cart,
    }
    return render(request, 'products/cart.html', context)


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
                        'item_removed': True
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
                    'item_removed': True
                })
            messages.info(request, 'Item removed from cart')
            return redirect('cart')
            
        if is_ajax:
            return JsonResponse({
                'status': 'success',
                'cart_count': cart.get_total_items(),
                'cart_total': float(cart.get_total_price()),
                'item_subtotal': float(cart_item.get_subtotal()),
                'item_quantity': cart_item.quantity
            })
    
    return redirect('cart')


@login_required(login_url='login')
def checkout(request):
    cart, created = Cart.objects.get_or_create(user=request.user)

    if not cart.items.exists():
        messages.warning(request, 'Your cart is empty.')
        return redirect('cart')

    if request.method == 'POST':
        full_name    = request.POST.get('full_name', '').strip()
        phone        = request.POST.get('phone', '').strip()
        address      = request.POST.get('address', '').strip()
        city         = request.POST.get('city', '').strip()
        state        = request.POST.get('state', 'Other').strip()
        pincode      = request.POST.get('pincode', '').strip()
        payment_method = request.POST.get('payment_method', 'cod')

        if not all([full_name, phone, address, city, pincode]):
            messages.error(request, 'Please fill in all required delivery fields.')
            return redirect('checkout')

        subtotal = cart.get_total_price()
        delivery_fee = 0 if subtotal >= 499 else 49
        total = subtotal + delivery_fee

        payment_status = 'pending'
        transaction_id = None

        order = Order.objects.create(
            user=request.user,
            total_price=total,
            shipping_address=address,
            shipping_city=city,
            shipping_state=state,
            shipping_pincode=pincode,
            phone_number=phone,
            payment_method=payment_method,
            payment_status=payment_status,
            transaction_id=transaction_id,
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

    context = {'cart': cart}
    return render(request, 'products/checkout.html', context)


@login_required(login_url='login')
def payment(request):
    order_id = request.POST.get('order_id') or request.GET.get('order_id')
    if not order_id:
        messages.error(request, 'Payment session not found.')
        return redirect('checkout')

    order = get_object_or_404(Order, id=order_id, user=request.user)
    if order.payment_method == 'cod':
        return redirect('order_success', order_id=order.id)

    if request.method == 'POST':
        payment_method = request.POST.get('payment_method', order.payment_method)
        transaction_id = request.POST.get('gateway_transaction_id', '').strip()
        if not transaction_id:
            transaction_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=12))

        order.payment_method = payment_method
        order.payment_status = 'completed'
        order.transaction_id = transaction_id
        order.save(update_fields=['payment_method', 'payment_status', 'transaction_id', 'updated_at'])

        finalize_order(order)
        messages.success(request, f'Payment successful for order #{order.id}.')
        return redirect('order_success', order_id=order.id)

    context = {'order': order}
    return render(request, 'products/payment.html', context)


@login_required(login_url='login')
def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'products/order_success.html', {'order': order})


@login_required(login_url='login')
def order_history(request):
    orders = Order.objects.filter(user=request.user)
    paginator = Paginator(orders, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    context = {
        'orders': page_obj.object_list,
        'page_obj': page_obj,
    }
    return render(request, 'products/order_history.html', context)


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
    context = {
        'order': order,
    }
    return render(request, 'products/order_detail.html', context)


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


# Admin/Management views
@login_required(login_url='login')
def manage_products(request):
    """View all products and categories - Admin page"""
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to access this page')
        return redirect('home')
    
    categories = Category.objects.all().order_by('name')
    products = Product.objects.all().order_by('-created_at')
    categories_page_obj = Paginator(categories, 10).get_page(request.GET.get('cat_page'))
    products_page_obj = Paginator(products, 10).get_page(request.GET.get('prod_page'))
    
    context = {
        'categories': categories_page_obj.object_list,
        'products': products_page_obj.object_list,
        'categories_page_obj': categories_page_obj,
        'products_page_obj': products_page_obj,
    }
    return render(request, 'products/manage_products.html', context)


@login_required(login_url='login')
def add_category(request):
    """Add a new category"""
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to access this page')
        return redirect('home')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        image = request.FILES.get('image')
        
        if name:
            category = Category.objects.create(
                name=name,
                description=description,
                image=image
            )
            messages.success(request, f'Category "{category.name}" added successfully!')
            return redirect('manage_products')
        else:
            messages.error(request, 'Category name is required')
    
    return render(request, 'products/add_category.html')


@login_required(login_url='login')
def edit_category(request, category_id):
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to access this page')
        return redirect('home')

    category = get_object_or_404(Category, id=category_id)
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        image = request.FILES.get('image')
        if not name:
            messages.error(request, 'Category name is required')
            return redirect('edit_category', category_id=category.id)
        category.name = name
        category.description = description
        if image:
            category.image = image
        category.save()
        messages.success(request, f'Category "{category.name}" updated successfully!')
        return redirect('manage_products')

    return render(request, 'products/edit_category.html', {'category': category})


@login_required(login_url='login')
def add_product(request):
    """Add a new product"""
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to access this page')
        return redirect('home')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        category_id = request.POST.get('category')
        description = request.POST.get('description', '')
        price = request.POST.get('price')
        unit = request.POST.get('unit', 'per unit')
        stock = request.POST.get('stock', 0)
        image = request.FILES.get('image')
        image_url = request.POST.get('image_url', '').strip()
        is_available = request.POST.get('is_available') == 'on'
        
        if name and category_id and price:
            try:
                category = Category.objects.get(id=category_id)
                product = Product.objects.create(
                    name=name,
                    category=category,
                    description=description,
                    price=price,
                    unit=unit,
                    stock=stock,
                    image=image,
                    is_available=is_available
                )
                if image_url:
                    downloaded_image, error = download_image_from_url(image_url, name)
                    if downloaded_image:
                        product.image.save(downloaded_image.name, downloaded_image, save=True)
                    elif error:
                        if image:
                            messages.warning(request, f'Image URL failed: {error}. Using uploaded image instead.')
                        else:
                            messages.warning(request, f'Product added, but image URL failed: {error}')
                messages.success(request, f'Product "{product.name}" added successfully!')
                return redirect('manage_products')
            except Category.DoesNotExist:
                messages.error(request, 'Invalid category selected')
            except Exception as e:
                messages.error(request, f'Error adding product: {str(e)}')
        else:
            messages.error(request, 'Please fill in all required fields')
    
    categories = Category.objects.all().order_by('name')
    context = {
        'categories': categories,
    }
    return render(request, 'products/add_product.html', context)


@login_required(login_url='login')
def quick_setup_catalog(request):
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to access this page')
        return redirect('home')

    catalog = {
        'Atta & Flour': [
            ('Aashirvaad Atta', 'Whole wheat flour for daily cooking.', 355, 'pack', 40),
            ('Maida Flour', 'Refined flour for bakery and snacks.', 58, 'kg', 30),
        ],
        'Rice & Grains': [
            ('Basmati Rice', 'Premium long grain rice.', 180, 'kg', 50),
            ('Kolam Rice', 'Daily use rice with rich aroma.', 72, 'kg', 60),
        ],
        'Oils & Ghee': [
            ('Sunflower Oil', 'Refined cooking oil for daily use.', 148, 'litre', 35),
            ('Cow Ghee', 'Rich aromatic ghee for home cooking.', 590, 'litre', 18),
        ],
        'Snacks & Biscuits': [
            ('Salted Namkeen', 'Crunchy tea-time snack.', 35, 'pack', 80),
            ('Glucose Biscuits', 'Popular household biscuit pack.', 28, 'pack', 100),
        ],
        'Household Essentials': [
            ('Detergent Powder', 'Effective cleaning detergent powder.', 95, 'pack', 45),
            ('Bath Soap', 'Gentle soap for family use.', 38, 'piece', 90),
        ],
    }

    created_count = 0
    for category_name, products in catalog.items():
        category, _ = Category.objects.get_or_create(
            name=category_name,
            defaults={'description': f'Essential items in {category_name.lower()}.'}
        )
        for name, description, price, unit, stock in products:
            _, created = Product.objects.get_or_create(
                name=name,
                category=category,
                defaults={
                    'description': description,
                    'price': price,
                    'unit': unit,
                    'stock': stock,
                    'is_available': True,
                }
            )
            if created:
                created_count += 1

    messages.success(request, f'Quick setup completed. Added {created_count} grocery products.')
    return redirect('manage_products')


@login_required(login_url='login')
def edit_product(request, product_id):
    """Edit an existing product"""
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to access this page')
        return redirect('home')
    
    product = get_object_or_404(Product, id=product_id)
    
    if request.method == 'POST':
        name = request.POST.get('name')
        category_id = request.POST.get('category')
        description = request.POST.get('description', '')
        price = request.POST.get('price')
        unit = request.POST.get('unit', 'per unit')
        stock = request.POST.get('stock', 0)
        image = request.FILES.get('image')
        image_url = request.POST.get('image_url', '').strip()
        is_available = request.POST.get('is_available') == 'on'
        
        if name and category_id and price:
            try:
                category = Category.objects.get(id=category_id)
                product.name = name
                product.category = category
                product.description = description
                product.price = price
                product.unit = unit
                product.stock = stock
                if image_url:
                    downloaded_image, error = download_image_from_url(image_url, name)
                    if downloaded_image:
                        product.image.save(downloaded_image.name, downloaded_image, save=False)
                    elif error:
                        if image:
                            product.image = image
                            messages.warning(request, f'Image URL failed: {error}. Using uploaded image instead.')
                        else:
                            messages.warning(request, f'Image URL failed: {error}')
                elif image:
                    product.image = image
                product.is_available = is_available
                product.save()
                
                messages.success(request, f'Product "{product.name}" updated successfully!')
                return redirect('manage_products')
            except Category.DoesNotExist:
                messages.error(request, 'Invalid category selected')
            except Exception as e:
                messages.error(request, f'Error updating product: {str(e)}')
        else:
            messages.error(request, 'Please fill in all required fields')
    
    categories = Category.objects.all().order_by('name')
    context = {
        'product': product,
        'categories': categories,
    }
    return render(request, 'products/edit_product.html', context)


@login_required(login_url='login')
def delete_product(request, product_id):
    """Delete a product"""
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to access this page')
        return redirect('home')
    
    product = get_object_or_404(Product, id=product_id)
    product_name = product.name
    product.delete()
    messages.success(request, f'Product "{product_name}" deleted successfully!')
    return redirect('manage_products')


# ─────────────────────────────────────────────────────────────────
# STORE OWNER  ─  Order Management
# ─────────────────────────────────────────────────────────────────

@login_required(login_url='login')
def owner_dashboard(request):
    """Store owner dashboard with order statistics"""
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Store owner privileges required.')
        return redirect('home')

    from django.db.models import Count, Sum
    from django.utils import timezone

    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='pending').count()
    approved_orders = Order.objects.filter(status='approved').count()
    delivered_orders = Order.objects.filter(status='delivered').count()
    cancelled_orders = Order.objects.filter(status='cancelled').count()
    total_revenue = Order.objects.filter(status='delivered').aggregate(Sum('total_price'))['total_price__sum'] or 0
    today_orders = Order.objects.filter(created_at__date=timezone.now().date()).count()
    recent_orders = Order.objects.all().order_by('-created_at')[:10]
    low_stock_products = Product.objects.filter(stock__lt=10, is_available=True).order_by('stock')[:5]
    total_products = Product.objects.count()
    total_categories = Category.objects.count()

    context = {
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'approved_orders': approved_orders,
        'delivered_orders': delivered_orders,
        'cancelled_orders': cancelled_orders,
        'total_revenue': total_revenue,
        'today_orders': today_orders,
        'recent_orders': recent_orders,
        'low_stock_products': low_stock_products,
        'total_products': total_products,
        'total_categories': total_categories,
    }
    return render(request, 'products/owner_dashboard.html', context)


@login_required(login_url='login')
def owner_orders(request):
    """List all orders with filter options for store owner"""
    if not request.user.is_staff:
        messages.error(request, 'Access denied.')
        return redirect('home')

    status_filter = request.GET.get('status', '')
    orders = Order.objects.all().order_by('-created_at')
    if status_filter:
        orders = orders.filter(status=status_filter)

    paginator = Paginator(orders, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'orders': page_obj.object_list,
        'page_obj': page_obj,
        'status_filter': status_filter,
        'status_choices': Order.STATUS_CHOICES,
    }
    return render(request, 'products/owner_orders.html', context)


@login_required(login_url='login')
def owner_order_detail(request, order_id):
    """Detail view of any order for store owner"""
    if not request.user.is_staff:
        messages.error(request, 'Access denied.')
        return redirect('home')

    order = get_object_or_404(Order, id=order_id)
    context = {'order': order}
    return render(request, 'products/owner_order_detail.html', context)


@login_required(login_url='login')
def update_order_status(request, order_id):
    """Update order status by store owner"""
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
        else:
            messages.error(request, 'Invalid status.')

    return redirect('owner_order_detail', order_id=order_id)
