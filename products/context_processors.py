from .models import Category, Cart

NON_GROCERY_KEYWORDS = ('milk', 'dairy', 'egg', 'vegetable', 'veg', 'fruit', 'juice', 'fresh')


def categories(request):
    categories_qs = Category.objects.all().order_by('name')
    for keyword in NON_GROCERY_KEYWORDS:
        categories_qs = categories_qs.exclude(name__icontains=keyword)
    return {'categories': categories_qs}


def cart_count(request):
    if request.user.is_authenticated:
        try:
            cart = Cart.objects.get(user=request.user)
            count = cart.items.count()
        except Cart.DoesNotExist:
            count = 0
    else:
        count = 0
    return {'cart_count': count}
