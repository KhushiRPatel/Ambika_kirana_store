from django.urls import path
from . import views

urlpatterns = [
    # ── Public / Browse ──────────────────────────────────────────────
    path('', views.home_view, name='home'),
    path('shop/', views.all_products, name='all_products'),
    path('shop/category/<int:category_id>/', views.products_by_category, name='products_by_category'),
    path('shop/<int:product_id>/', views.product_detail, name='product_detail'),

    # ── Cart ─────────────────────────────────────────────────────────
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:item_id>/', views.update_cart, name='update_cart'),

    # ── Checkout & Orders ─────────────────────────────────────────────
    path('checkout/', views.checkout, name='checkout'),
    path('payment/', views.payment, name='payment'),          # legacy → redirects to checkout
    path('orders/', views.order_history, name='order_history'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('orders/<int:order_id>/success/', views.order_success, name='order_success'),
    path('profile/', views.profile_view, name='profile'),

    # ── Owner / Staff – Product Management ───────────────────────────
    path('owner/products/', views.manage_products, name='manage_products'),
    path('owner/products/add/', views.add_product, name='add_product'),
    path('owner/products/<int:product_id>/edit/', views.edit_product, name='edit_product'),
    path('owner/products/<int:product_id>/delete/', views.delete_product, name='delete_product'),
    path('owner/categories/add/', views.add_category, name='add_category'),
    path('owner/categories/<int:category_id>/edit/', views.edit_category, name='edit_category'),
    path('owner/catalog/quick-setup/', views.quick_setup_catalog, name='quick_setup_catalog'),

    # ── Owner / Staff – Order Management ────────────────────────────
    path('owner/', views.owner_dashboard, name='owner_dashboard'),
    path('owner/orders/', views.owner_orders, name='owner_orders'),
    path('owner/orders/<int:order_id>/', views.owner_order_detail, name='owner_order_detail'),
    path('owner/orders/<int:order_id>/update/', views.update_order_status, name='update_order_status'),
]
