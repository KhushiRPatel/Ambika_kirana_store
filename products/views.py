from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.core.files.base import ContentFile
from django.utils.text import slugify
from .models import Category, Product
import urllib.request
from urllib.parse import urlparse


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




def search_autocomplete(request):
    query = request.GET.get('q', '').strip()
    if len(query) < 2:
        return JsonResponse({'results': []})
    products = (
        Product.objects.filter(name__icontains=query, is_available=True)
        .values('id', 'name', 'price', 'unit')[:8]
    )
    results = [
        {'id': p['id'], 'name': p['name'], 'price': str(p['price']), 'unit': p['unit']}
        for p in products
    ]
    return JsonResponse({'results': results})


def products_by_category(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    products = Product.objects.filter(is_available=True, category=category)
    paginator = Paginator(products, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    categories = Category.objects.all()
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
    products = (
        Product.objects.filter(is_available=True)
        .order_by(sort_map.get(sort, '-created_at'))
    )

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
    product = get_object_or_404(Product.objects.filter(is_available=True), id=product_id)
    context = {
        'product': product,
    }
    return render(request, 'products/product_detail.html', context)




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


@login_required(login_url='login')
def owner_dashboard(request):
    """Store owner dashboard with order statistics"""
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Store owner privileges required.')
        return redirect('home')

    from django.db.models import Sum
    from django.utils import timezone
    from cart.models import Order

    total_orders    = Order.objects.count()
    pending_orders  = Order.objects.filter(status='pending').count()
    approved_orders = Order.objects.filter(status='approved').count()
    delivered_orders = Order.objects.filter(status='delivered').count()
    cancelled_orders = Order.objects.filter(status='cancelled').count()
    total_revenue   = Order.objects.filter(status='delivered').aggregate(Sum('total_price'))['total_price__sum'] or 0
    today_orders    = Order.objects.filter(created_at__date=timezone.now().date()).count()
    recent_orders   = Order.objects.all().order_by('-created_at')[:10]
    low_stock_products = Product.objects.filter(stock__lt=10, is_available=True).order_by('stock')[:5]
    total_products  = Product.objects.count()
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
