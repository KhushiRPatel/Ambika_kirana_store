from django.urls import path
from . import views

urlpatterns = [
    # Cart
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:item_id>/', views.update_cart, name='update_cart'),

    # Checkout & Orders
    path('checkout/', views.checkout, name='checkout'),
    path('payment/', views.payment, name='payment'),
    path('orders/', views.order_history, name='order_history'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('orders/<int:order_id>/success/', views.order_success, name='order_success'),
    path('profile/', views.profile_view, name='profile'),

    # Return Requests
    path('orders/<int:order_id>/return/', views.request_return, name='request_return'),
    path('returns/', views.my_returns, name='my_returns'),

    # Owner – Order Management
    path('owner/orders/', views.owner_orders, name='owner_orders'),
    path('owner/orders/<int:order_id>/', views.owner_order_detail, name='owner_order_detail'),
    path('owner/orders/<int:order_id>/update/', views.update_order_status, name='update_order_status'),
    path('owner/returns/', views.owner_returns, name='owner_returns'),
    path('owner/returns/<int:return_id>/update/', views.update_return, name='update_return'),
]
