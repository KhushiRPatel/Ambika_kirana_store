import os
import sys
import django
from django.core.files import File

# Setup django environment
sys.path.append(r'c:\Django-WebApp\e_commerce_webapp')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'e_commerce_webapp.settings')
django.setup()

from products.models import Product, Category

# Images paths (the generated images)
artifact_dir = r"C:\Users\stadmin\.gemini\antigravity\brain\0095dc58-7faf-44f6-b8a3-b7fff31db65f"

image_files = {
    'Tomatoes': [f for f in os.listdir(artifact_dir) if f.startswith('tomatoes_') and f.endswith('.png')][0],
    'Bread': [f for f in os.listdir(artifact_dir) if f.startswith('bread_') and f.endswith('.png')][0],
    'Milk': [f for f in os.listdir(artifact_dir) if f.startswith('milk_') and f.endswith('.png')][0],
    'Eggs': [f for f in os.listdir(artifact_dir) if f.startswith('eggs_') and f.endswith('.png')][0],
    'Spinach': [f for f in os.listdir(artifact_dir) if f.startswith('spinach_') and f.endswith('.png')][0],
    'Olive Oil': [f for f in os.listdir(artifact_dir) if f.startswith('olive_oil_') and f.endswith('.png')][0],
}


def run():
    print("Deleting old categories and products...")
    Category.objects.all().delete()
    
    cat_veg = Category.objects.create(name='Vegetables & Fruits', description='Freshly harvested organic vegetables and fruits.')
    cat_dairy = Category.objects.create(name='Dairy & Eggs', description='Premium dairy products and farm fresh eggs.')
    cat_bakery = Category.objects.create(name='Bakery', description='Freshly baked breads and pastries.')
    cat_pantry = Category.objects.create(name='Pantry & Oils', description='Essentials for your cooking needs.')

    items = [
        {
            'name': 'Fresh Red Tomatoes',
            'category': cat_veg,
            'description': 'Hand-picked organic red tomatoes perfect for salads and cooking.',
            'price': 45.00,
            'unit': 'kg',
            'stock': 150,
            'img_key': 'Tomatoes',
        },
        {
            'name': 'Premium Whole Wheat Bread',
            'category': cat_bakery,
            'description': 'Freshly baked, high-fiber whole wheat sliced bread.',
            'price': 60.00,
            'unit': 'loaf',
            'stock': 40,
            'img_key': 'Bread',
        },
        {
            'name': 'Farm Fresh Organic Milk',
            'category': cat_dairy,
            'description': 'Pure, pasteurized, organic cow milk in a glass bottle.',
            'price': 85.00,
            'unit': 'liter',
            'stock': 80,
            'img_key': 'Milk',
        },
        {
            'name': 'Farm Fresh Brown Eggs',
            'category': cat_dairy,
            'description': 'Cage-free, protein-rich brown eggs from organic farms.',
            'price': 120.00,
            'unit': 'dozen',
            'stock': 60,
            'img_key': 'Eggs',
        },
        {
            'name': 'Organic Spinach Bundle',
            'category': cat_veg,
            'description': 'Crisp and vibrant raw spinach leaves for a healthy diet.',
            'price': 30.00,
            'unit': 'bundle',
            'stock': 100,
            'img_key': 'Spinach',
        },
        {
            'name': 'Extra Virgin Olive Oil',
            'category': cat_pantry,
            'description': 'Cold-pressed premium extra virgin olive oil ideal for cooking and dressings.',
            'price': 450.00,
            'unit': 'bottle (500ml)',
            'stock': 50,
            'img_key': 'Olive Oil',
        }
    ]

    for item in items:
        p = Product(
            name=item['name'],
            category=item['category'],
            description=item['description'],
            price=item['price'],
            unit=item['unit'],
            stock=item['stock'],
            is_available=True
        )
        # Attach image
        img_path = os.path.join(artifact_dir, image_files[item['img_key']])
        with open(img_path, 'rb') as f:
            p.image.save(image_files[item['img_key']], File(f), save=False)
        p.save()
        print(f"Created {p.name}")

if __name__ == '__main__':
    run()
