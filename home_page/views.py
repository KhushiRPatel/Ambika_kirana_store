from django.shortcuts import render
from products.models import Category, Product

NON_GROCERY_KEYWORDS = ('milk', 'dairy', 'egg', 'vegetable', 'veg', 'fruit', 'juice', 'fresh')


def _grocery_products():
    qs = Product.objects.filter(is_available=True)
    for kw in NON_GROCERY_KEYWORDS:
        qs = qs.exclude(name__icontains=kw).exclude(category__name__icontains=kw)
    return qs


def _grocery_categories():
    qs = Category.objects.all()
    for kw in NON_GROCERY_KEYWORDS:
        qs = qs.exclude(name__icontains=kw)
    return qs


def home_view(request):
    categories = _grocery_categories()
    featured_products = _grocery_products().order_by('-created_at')[:8]
    context = {
        'categories': categories,
        'featured_products': featured_products,
    }
    return render(request, 'products/home.html', context)
