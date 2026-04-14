from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group, Permission
from django.contrib.contenttypes.models import ContentType
from products.models import Product, Category, Order


class Command(BaseCommand):
    help = 'Create default users: admin, store owner, and customer'

    def handle(self, *args, **kwargs):
        admin_group, _ = Group.objects.get_or_create(name='Admin')
        store_owner_group, _ = Group.objects.get_or_create(name='Store Owner')
        customer_group, _ = Group.objects.get_or_create(name='Customer')

        for model in [Product, Category, Order]:
            ct = ContentType.objects.get_for_model(model)
            for perm in Permission.objects.filter(content_type=ct):
                store_owner_group.permissions.add(perm)

        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={'email': 'admin@freshmart.com', 'is_staff': True, 'is_superuser': True}
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            admin_user.groups.add(admin_group)
            self.stdout.write(self.style.SUCCESS('✓ Admin created: admin / admin123'))
        else:
            self.stdout.write(self.style.WARNING('Admin already exists'))

        owner, created = User.objects.get_or_create(
            username='storeowner',
            defaults={'email': 'owner@freshmart.com', 'is_staff': True, 'is_superuser': False}
        )
        if created:
            owner.set_password('owner123')
            owner.save()
            owner.groups.add(store_owner_group)
            self.stdout.write(self.style.SUCCESS('✓ Store Owner created: storeowner / owner123'))
        else:
            self.stdout.write(self.style.WARNING('Store owner already exists'))

        customer, created = User.objects.get_or_create(
            username='customer',
            defaults={'email': 'customer@freshmart.com', 'is_staff': False, 'is_superuser': False}
        )
        if created:
            customer.set_password('customer123')
            customer.save()
            customer.groups.add(customer_group)
            self.stdout.write(self.style.SUCCESS('✓ Customer created: customer / customer123'))
        else:
            self.stdout.write(self.style.WARNING('Customer already exists'))

        self.stdout.write(self.style.SUCCESS('\n=== Setup Complete ==='))
        self.stdout.write('admin / admin123  →  Full admin access')
        self.stdout.write('storeowner / owner123  →  Store owner dashboard')
        self.stdout.write('customer / customer123  →  Customer shopping')


    def handle(self, *args, **kwargs):
        # Create groups
        admin_group, _ = Group.objects.get_or_create(name='Admin')
        store_owner_group, _ = Group.objects.get_or_create(name='Store Owner')
        customer_group, _ = Group.objects.get_or_create(name='Customer')

        # Get content types
        product_content_type = ContentType.objects.get_for_model(Product)
        category_content_type = ContentType.objects.get_for_model(Category)

        # Get CRUD permissions for products and categories
        product_permissions = Permission.objects.filter(content_type=product_content_type)
        category_permissions = Permission.objects.filter(content_type=category_content_type)

        # Assign permissions to Store Owner group (CRUD on products and categories)
        for perm in product_permissions:
            store_owner_group.permissions.add(perm)
        for perm in category_permissions:
            store_owner_group.permissions.add(perm)

        self.stdout.write(self.style.SUCCESS('Groups created successfully'))

        # Create Admin user
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@grocery.com',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            admin_user.groups.add(admin_group)
            self.stdout.write(self.style.SUCCESS(
                f'✓ Admin user created - Username: admin, Password: admin123'
            ))
        else:
            self.stdout.write(self.style.WARNING('Admin user already exists'))

        # Create Store Owner user
        store_owner, created = User.objects.get_or_create(
            username='storeowner',
            defaults={
                'email': 'owner@grocery.com',
                'is_staff': True,  # Can access admin pages
                'is_superuser': False,
            }
        )
        if created:
            store_owner.set_password('owner123')
            store_owner.save()
            store_owner.groups.add(store_owner_group)
            self.stdout.write(self.style.SUCCESS(
                f'✓ Store Owner user created - Username: storeowner, Password: owner123'
            ))
        else:
            self.stdout.write(self.style.WARNING('Store Owner user already exists'))

        # Create Customer user
        customer, created = User.objects.get_or_create(
            username='customer',
            defaults={
                'email': 'customer@grocery.com',
                'is_staff': False,
                'is_superuser': False,
            }
        )
        if created:
            customer.set_password('customer123')
            customer.save()
            customer.groups.add(customer_group)
            self.stdout.write(self.style.SUCCESS(
                f'✓ Customer user created - Username: customer, Password: customer123'
            ))
        else:
            self.stdout.write(self.style.WARNING('Customer user already exists'))

        self.stdout.write(self.style.SUCCESS('\n=== User Setup Complete ==='))
        self.stdout.write(self.style.SUCCESS('\nThree user types created:'))
        self.stdout.write('1. Admin (username: admin, password: admin123) - Full access to everything')
        self.stdout.write('2. Store Owner (username: storeowner, password: owner123) - CRUD access to products/categories')
        self.stdout.write('3. Customer (username: customer, password: customer123) - Regular shopping access')
