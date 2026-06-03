from django.urls import path
from . import views

urlpatterns = [
    # Browse
    path('shop/search/', views.search_autocomplete, name='search_autocomplete'),
    path('shop/', views.all_products, name='all_products'),
    path('shop/category/<int:category_id>/', views.products_by_category, name='products_by_category'),
    path('shop/<int:product_id>/', views.product_detail, name='product_detail'),

    # Owner – Product Management
    path('owner/', views.owner_dashboard, name='owner_dashboard'),
    path('owner/products/', views.manage_products, name='manage_products'),
    path('owner/products/add/', views.add_product, name='add_product'),
    path('owner/products/<int:product_id>/edit/', views.edit_product, name='edit_product'),
    path('owner/products/<int:product_id>/delete/', views.delete_product, name='delete_product'),
    path('owner/categories/add/', views.add_category, name='add_category'),
    path('owner/categories/<int:category_id>/edit/', views.edit_category, name='edit_category'),
    path('owner/catalog/quick-setup/', views.quick_setup_catalog, name='quick_setup_catalog'),
]
