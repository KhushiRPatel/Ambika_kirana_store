from django.contrib import admin
from django import forms
from django.core.files.base import ContentFile
from django.utils.text import slugify
import urllib.request
from urllib.parse import urlparse
from django.contrib import messages
from .models import Category, Product, Cart, CartItem, Order, OrderItem

def download_image_from_url(image_url, fallback_name):
    if not image_url:
        return None
    try:
        parsed = urlparse(image_url.strip())
        if parsed.scheme not in ('http', 'https'):
            return None

        req = urllib.request.Request(
            image_url,
            headers={'User-Agent': 'Mozilla/5.0 (compatible; AmbikaKiranaBot/1.0)'}
        )
        with urllib.request.urlopen(req, timeout=15) as response:
            content_type = response.headers.get('Content-Type', '')
            if not content_type.startswith('image/'):
                return None
            image_bytes = response.read()

        ext = content_type.split('/')[-1].split(';')[0].strip().lower() or 'jpg'
        if ext == 'jpeg':
            ext = 'jpg'
        if ext == 'svg+xml':
            ext = 'svg'
        if ext not in ('jpg', 'png', 'webp', 'gif', 'svg'):
            ext = 'jpg'
        filename = f"{slugify(fallback_name) or 'product'}_url.{ext}"
        return ContentFile(image_bytes, name=filename)
    except Exception:
        return None


class ProductAdminForm(forms.ModelForm):
    image_url = forms.URLField(
        required=False,
        help_text='Optional: paste online image URL and save.'
    )

    class Meta:
        model = Product
        fields = '__all__'


# Register your models here.

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductAdminForm
    list_display = ['name', 'category', 'price', 'unit', 'stock', 'is_available', 'created_at']
    list_filter = ['category', 'is_available', 'created_at']
    search_fields = ['name', 'description']
    list_editable = ['price', 'stock', 'is_available']

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        image_url = form.cleaned_data.get('image_url')
        if image_url:
            downloaded = download_image_from_url(image_url, obj.name)
            if downloaded:
                obj.image.save(downloaded.name, downloaded, save=True)
            elif form.cleaned_data.get('image'):
                self.message_user(
                    request,
                    'Image URL failed. Using uploaded image instead.',
                    level=messages.WARNING,
                )


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['user', 'created_at', 'updated_at']
    search_fields = ['user__username']


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ['cart', 'product', 'quantity', 'added_at']
    search_fields = ['product__name', 'cart__user__username']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'status', 'total_price', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['user__username', 'shipping_city']
    list_editable = ['status']


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'product', 'quantity', 'price']
    search_fields = ['product__name', 'order__user__username']
