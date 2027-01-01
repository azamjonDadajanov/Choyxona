"""Create realistic demo data: restaurant, staff, menu, warehouse, recipes, tables and sample orders.

Usage:
    python manage.py seed_demo
    python manage.py seed_demo --reset   # delete existing demo restaurant first

Passwords come from the DEMO_PASSWORD environment variable. The default is a
development-only value shown in the README and must never be used in production.
"""
import os
from datetime import time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.expenses.models import Expense, ExpenseCategory
from apps.menu.models import Category, MenuItem
from apps.orders import services as order_services
from apps.payments.services import add_payment
from apps.recipes.models import RecipeItem
from apps.reservations.models import Reservation
from apps.reservations.services import create_reservation, transition_reservation
from apps.restaurants.models import Restaurant
from apps.reviews.services import create_review
from apps.tables.models import Table
from apps.users.models import User
from apps.warehouse.models import Ingredient
from apps.warehouse.services import receive_stock

DEMO_PASSWORD = os.environ.get("DEMO_PASSWORD", "Demo12345!")

IMAGE_BASE = "https://images.unsplash.com/photo-"
IMAGES = {
    "plov": IMAGE_BASE + "1512058564366-18510be2db19?auto=format&fit=crop&w=900&q=80",
    "shashlik": IMAGE_BASE + "1529193591184-b1d58069ecdd?auto=format&fit=crop&w=900&q=80",
    "lagman": IMAGE_BASE + "1552611052-33e04de081de?auto=format&fit=crop&w=900&q=80",
    "samsa": IMAGE_BASE + "1601050690597-df0568f70950?auto=format&fit=crop&w=900&q=80",
    "manti": IMAGE_BASE + "1496116218417-1a781b1c416c?auto=format&fit=crop&w=900&q=80",
    "tea": IMAGE_BASE + "1544787219-7f47ccb76574?auto=format&fit=crop&w=900&q=80",
    "salad": IMAGE_BASE + "1512621776951-a57141f2eefd?auto=format&fit=crop&w=900&q=80",
    "dessert": IMAGE_BASE + "1551024506-0bccd828d307?auto=format&fit=crop&w=900&q=80",
    "soup": IMAGE_BASE + "1547592166-23ac45744acd?auto=format&fit=crop&w=900&q=80",
}


class Command(BaseCommand):
    help = "Seed a realistic Choyxona demo dataset (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete the existing demo restaurant and its data first.")

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            for existing in Restaurant.objects.filter(name="Choyxona Navoi"):
                self._reset_demo(existing)

        restaurant, _ = Restaurant.objects.get_or_create(
            name="Choyxona Navoi",
            defaults={
                "description": (
                    "An Uzbek teahouse in the heart of Tashkent. We serve national dishes cooked in a tandoor "
                    "and fragrant tea brewed in traditional teapots."
                ),
                "address": "Navoi street 12, Tashkent",
                "phone": "+998 71 200 12 12",
                "email": "hello@choyxona.uz",
                "working_hours_open": time(9, 0),
                "working_hours_close": time(23, 0),
                "working_days": [0, 1, 2, 3, 4, 5, 6],
                "currency": "UZS",
                "settings": {"language_default": "uz", "receipt_footer": "Rahmat! Thank you for visiting."},
            },
        )

        staff = self._create_staff(restaurant)
        ingredients = self._create_ingredients(restaurant, staff["warehouse"])
        menu_items = self._create_menu(restaurant)
        self._create_recipes(restaurant, menu_items, ingredients)
        tables = self._create_tables(restaurant)
        self._create_expenses(restaurant, staff["owner"])
        self._create_sample_orders(restaurant, staff, menu_items, tables)

        self.stdout.write(self.style.SUCCESS("Demo data is ready."))
        self.stdout.write(f"Restaurant: {restaurant.name} (id={restaurant.id})")
        self.stdout.write(f"Demo password for all accounts: {DEMO_PASSWORD}")
        for role, user in staff.items():
            self.stdout.write(f"  {role:18} {user.email}")
        self.stdout.write("  customer           customer@choyxona.uz")
        self.stdout.write("Run: python manage.py createsuperuser (for Django Admin access)")

    def _reset_demo(self, restaurant):
        """Delete all data of a demo restaurant in dependency order (protected FKs)."""
        from apps.notifications.models import Notification
        from apps.orders.models import Order, OrderItem, OrderStatusHistory
        from apps.payments.models import Payment, Refund
        from apps.recipes.models import StockReservation
        from apps.reviews.models import Review
        from apps.warehouse.models import StockMovement
        from core.models import AuditLog

        StockReservation.objects.filter(restaurant=restaurant).delete()
        StockMovement.objects.filter(restaurant=restaurant).delete()
        Refund.objects.filter(restaurant=restaurant).delete()
        Payment.objects.filter(restaurant=restaurant).delete()
        Review.objects.filter(restaurant=restaurant).delete()
        OrderStatusHistory.objects.filter(order__restaurant=restaurant).delete()
        OrderItem.objects.filter(order__restaurant=restaurant).delete()
        Order.objects.filter(restaurant=restaurant).delete()
        Reservation.objects.filter(restaurant=restaurant).delete()
        RecipeItem.objects.filter(restaurant=restaurant).delete()
        MenuItem.objects.filter(restaurant=restaurant).delete()
        Category.objects.filter(restaurant=restaurant).delete()
        Ingredient.objects.filter(restaurant=restaurant).delete()
        Table.objects.filter(restaurant=restaurant).delete()
        Expense.objects.filter(restaurant=restaurant).delete()
        ExpenseCategory.objects.filter(restaurant=restaurant).delete()
        Notification.objects.filter(restaurant=restaurant).delete()
        AuditLog.objects.filter(restaurant=restaurant).delete()
        restaurant.delete()

    def _user(self, email, role, restaurant, **extra):
        user = User.objects.filter(email=email).first()
        if user is None:
            user = User.objects.create_user(email=email, password=DEMO_PASSWORD, role=role, restaurant=restaurant, **extra)
        else:
            user.role = role
            user.restaurant = restaurant
            user.is_active = True
            for key, value in extra.items():
                setattr(user, key, value)
            user.save()
        return user

    def _create_staff(self, restaurant):
        staff = {
            "owner": self._user("owner@choyxona.uz", User.Role.OWNER, restaurant, first_name="Aziz", last_name="Karimov", phone="+998901112233"),
            "manager": self._user("manager@choyxona.uz", User.Role.MANAGER, restaurant, first_name="Dilnoza", last_name="Rasulova", phone="+998901112244"),
            "waiter": self._user("waiter@choyxona.uz", User.Role.WAITER, restaurant, first_name="Jasur", last_name="Toshmatov", phone="+998901112255"),
            "cook": self._user("cook@choyxona.uz", User.Role.COOK, restaurant, first_name="Bekzod", last_name="Yusupov", phone="+998901112266"),
            "cashier": self._user("cashier@choyxona.uz", User.Role.CASHIER, restaurant, first_name="Madina", last_name="Aliyeva", phone="+998901112277"),
            "warehouse": self._user("warehouse@choyxona.uz", User.Role.WAREHOUSE_MANAGER, restaurant, first_name="Olim", last_name="Saidov", phone="+998901112288"),
        }
        self._user("customer@choyxona.uz", User.Role.CUSTOMER, restaurant, first_name="Nodira", last_name="Hasanova", phone="+998901112299")
        return staff

    def _create_ingredients(self, restaurant, warehouse_user):
        data = [
            ("Rice (Devzira)", "KG", "30", "20", "18000"),
            ("Beef", "KG", "120", "15", "95000"),
            ("Lamb", "KG", "140", "12", "110000"),
            ("Carrots", "KG", "12", "10", "6000"),
            ("Onions", "KG", "8", "8", "3500"),
            ("Vegetable oil", "L", "22", "10", "17000"),
            ("Wheat flour", "KG", "9", "15", "5500"),
            ("Chickpeas", "KG", "25", "6", "15000"),
            ("Green tea", "KG", "4", "3", "90000"),
            ("Tomatoes", "KG", "14", "8", "8000"),
            ("Cucumbers", "KG", "10", "8", "6000"),
            ("Dill", "KG", "15", "2", "12000"),
            ("Sugar", "KG", "6", "5", "7000"),
            ("Nuts (walnut)", "KG", "18", "2", "60000"),
            ("Eggs", "PCS", "200", "60", "1200"),
        ]
        ingredients = {}
        for name, unit, stock, min_stock, price in data:
            ingredient, created = Ingredient.objects.get_or_create(
                restaurant=restaurant,
                name=name,
                defaults={"unit": unit, "min_stock": Decimal(min_stock), "purchase_price": Decimal(price)},
            )
            ingredients[name] = ingredient
            if created:
                receive_stock(ingredient.pk, Decimal(stock), Decimal(price), user=warehouse_user, note="Initial stock")
        return ingredients

    def _create_menu(self, restaurant):
        categories = {}
        for order, (name, name_ru, image_key) in enumerate(
            [
                ("Main dishes", "Основные блюда", "plov"),
                ("Grill", "Мангал", "shashlik"),
                ("Soups", "Супы", "soup"),
                ("Bakery", "Выпечка", "samsa"),
                ("Salads", "Салаты", "salad"),
                ("Drinks", "Напитки", "tea"),
                ("Desserts", "Десерты", "dessert"),
            ]
        ):
            category, _ = Category.objects.get_or_create(
                restaurant=restaurant,
                name=name,
                defaults={"name_ru": name_ru, "sort_order": order, "image_url": IMAGES[image_key]},
            )
            categories[name] = category

        items = [
            ("Osh (Plov)", "Плов", "Main dishes", 32000, 25, "plov", "Traditional Tashkent plov with devzira rice, beef and yellow carrots.", True),
            ("Kovurma Lagman", "Лагман", "Main dishes", 28000, 20, "lagman", "Hand-pulled noodles with beef and vegetables.", False),
            ("Tandir Lamb", "Баранина в тандыре", "Main dishes", 52000, 35, "shashlik", "Slow-cooked lamb from the tandoor.", True),
            ("Beef Shashlik", "Шашлык из говядины", "Grill", 16000, 15, "shashlik", "Grilled beef skewer with onions and sumac.", True),
            ("Lamb Shashlik", "Шашлык из баранины", "Grill", 19000, 15, "shashlik", "Tender lamb skewer, charcoal grilled.", False),
            ("Chicken Shashlik", "Шашлык из курицы", "Grill", 13000, 15, "shashlik", "Marinated chicken skewer.", False),
            ("Mastava", "Мастава", "Soups", 22000, 15, "soup", "Rice soup with vegetables and beef.", False),
            ("Shurpa", "Шурпа", "Soups", 30000, 30, "soup", "Rich lamb soup with chickpeas and vegetables.", False),
            ("Tandir Samsa", "Самса из тандыра", "Bakery", 7000, 8, "samsa", "Crispy samsa with beef and onion.", True),
            ("Manti", "Манты", "Bakery", 9000, 20, "manti", "Steamed dumplings with lamb and onion (1 pc).", False),
            ("Achichuk Salad", "Салат Ачичук", "Salads", 12000, 7, "salad", "Tomato and onion salad with fresh herbs.", False),
            ("Vitamin Salad", "Витаминный салат", "Salads", 14000, 8, "salad", "Cucumber, tomato and dill salad.", False),
            ("Green Tea Pot", "Зелёный чай (чайник)", "Drinks", 6000, 5, "tea", "Fragrant green tea in a traditional teapot.", True),
            ("Black Tea Pot", "Чёрный чай (чайник)", "Drinks", 6000, 5, "tea", "Classic black tea in a teapot.", False),
            ("Compote", "Компот", "Drinks", 8000, 5, "tea", "Homemade fruit compote.", False),
            ("Chak-chak", "Чак-чак", "Desserts", 15000, 5, "dessert", "Honey pastry with walnuts.", False),
            ("Halva", "Халва", "Desserts", 12000, 5, "dessert", "Traditional halva with walnuts.", False),
        ]
        menu_items = {}
        for name, name_ru, category, price, prep, image_key, description, featured in items:
            item, _ = MenuItem.objects.get_or_create(
                restaurant=restaurant,
                name=name,
                defaults={
                    "category": categories[category],
                    "name_ru": name_ru,
                    "description": description,
                    "price": Decimal(price),
                    "prep_time_minutes": prep,
                    "image_url": IMAGES[image_key],
                    "is_featured": featured,
                    "is_available": True,
                },
            )
            menu_items[name] = item
        return menu_items

    def _create_recipes(self, restaurant, menu_items, ingredients):
        recipes = {
            "Osh (Plov)": [("Rice (Devzira)", "0.200"), ("Beef", "0.120"), ("Carrots", "0.100"), ("Onions", "0.050"), ("Vegetable oil", "0.040")],
            "Kovurma Lagman": [("Wheat flour", "0.150"), ("Beef", "0.100"), ("Tomatoes", "0.060"), ("Onions", "0.040"), ("Vegetable oil", "0.030")],
            "Tandir Lamb": [("Lamb", "0.250"), ("Onions", "0.050")],
            "Beef Shashlik": [("Beef", "0.090"), ("Onions", "0.030")],
            "Lamb Shashlik": [("Lamb", "0.090"), ("Onions", "0.030")],
            "Chicken Shashlik": [("Onions", "0.020"), ("Vegetable oil", "0.010")],
            "Mastava": [("Rice (Devzira)", "0.060"), ("Beef", "0.060"), ("Tomatoes", "0.050"), ("Onions", "0.030")],
            "Shurpa": [("Lamb", "0.150"), ("Chickpeas", "0.040"), ("Carrots", "0.060"), ("Tomatoes", "0.050")],
            "Tandir Samsa": [("Wheat flour", "0.080"), ("Beef", "0.060"), ("Onions", "0.040")],
            "Manti": [("Wheat flour", "0.050"), ("Lamb", "0.050"), ("Onions", "0.030")],
            "Achichuk Salad": [("Tomatoes", "0.150"), ("Onions", "0.050"), ("Dill", "0.010")],
            "Vitamin Salad": [("Cucumbers", "0.120"), ("Tomatoes", "0.080"), ("Dill", "0.010")],
            "Green Tea Pot": [("Green tea", "0.010")],
            "Black Tea Pot": [("Green tea", "0.010")],
            "Chak-chak": [("Wheat flour", "0.060"), ("Nuts (walnut)", "0.020"), ("Sugar", "0.030")],
            "Halva": [("Nuts (walnut)", "0.030"), ("Sugar", "0.040")],
        }
        for menu_name, rows in recipes.items():
            menu_item = menu_items[menu_name]
            for ingredient_name, qty in rows:
                RecipeItem.objects.get_or_create(
                    menu_item=menu_item,
                    ingredient=ingredients[ingredient_name],
                    defaults={"restaurant": restaurant, "quantity": Decimal(qty)},
                )

    def _create_tables(self, restaurant):
        data = [
            ("1", 4, "REGULAR", "Window side"),
            ("2", 4, "REGULAR", "Near the tandoor"),
            ("3", 2, "REGULAR", "Bar table"),
            ("4", 6, "REGULAR", "Family table"),
            ("5", 6, "VIP", "VIP hall"),
            ("6", 8, "PRIVATE_ROOM", "Private room with separate entrance"),
            ("7", 10, "PRIVATE_ROOM", "Banquet room"),
            ("8", 4, "OUTDOOR", "Summer terrace"),
            ("9", 4, "OUTDOOR", "Summer terrace"),
            ("10", 2, "OUTDOOR", "Terrace, garden view"),
        ]
        tables = {}
        for number, capacity, table_type, description in data:
            table, _ = Table.objects.get_or_create(
                restaurant=restaurant,
                number=number,
                defaults={"capacity": capacity, "table_type": table_type, "description": description, "status": "FREE"},
            )
            tables[number] = table
        return tables

    def _create_expenses(self, restaurant, owner):
        categories = {}
        for name in ["Rent", "Utilities", "Salaries", "Products", "Marketing", "Maintenance", "Other"]:
            category, _ = ExpenseCategory.objects.get_or_create(restaurant=restaurant, name=name)
            categories[name] = category
        today = timezone.localdate()
        expenses = [
            ("Rent", "6500000", today.replace(day=1), "Monthly rent"),
            ("Utilities", "1200000", today.replace(day=1) + timedelta(days=2), "Electricity and water"),
            ("Marketing", "800000", today - timedelta(days=3), "Social media ads"),
            ("Maintenance", "450000", today - timedelta(days=1), "Tandoor repair"),
        ]
        for category, amount, date, description in expenses:
            Expense.objects.get_or_create(
                restaurant=restaurant,
                category=categories[category],
                date=date,
                description=description,
                defaults={"amount": Decimal(amount), "created_by": owner},
            )

    def _create_sample_orders(self, restaurant, staff, menu_items, tables):
        customer = User.objects.filter(email="customer@choyxona.uz").first()
        if order_services.Order.objects.filter(restaurant=restaurant).exists():
            return
        today = timezone.localdate()
        now = timezone.now()

        def make_order(items, order_type="TAKEAWAY", table=None, actor=None, is_staff=True, customer_user=None,
                       final_status="COMPLETED", pay=True, days_ago=0, waiter=None):
            created = order_services.create_order(
                restaurant=restaurant,
                actor=actor or staff["waiter"],
                items=items,
                order_type=order_type,
                table=table,
                waiter=waiter if waiter is not None else (staff["waiter"] if is_staff else None),
                customer=customer_user,
                customer_name=(customer_user.full_name if customer_user else "Walk-in guest"),
                customer_phone=(customer_user.phone if customer_user else "+998901234567"),
                is_staff_order=is_staff,
            )[0]
            if days_ago:
                shift = timedelta(days=days_ago)
                order_services.Order.objects.filter(pk=created.pk).update(
                    created_at=now - shift, accepted_at=now - shift + timedelta(minutes=3)
                )
                created.refresh_from_db()
            if final_status in ("ACCEPTED", "PREPARING", "READY", "SERVED", "COMPLETED"):
                order_services.transition_order(created.pk, "accept", actor or staff["waiter"])
            if final_status in ("PREPARING", "READY", "SERVED", "COMPLETED"):
                order_services.transition_order(created.pk, "prepare", staff["cook"])
            if final_status in ("READY", "SERVED", "COMPLETED"):
                order_services.transition_order(created.pk, "ready", staff["cook"])
            if final_status in ("SERVED", "COMPLETED"):
                order_services.transition_order(created.pk, "serve", staff["waiter"])
            if final_status == "COMPLETED":
                order_services.transition_order(created.pk, "complete", staff["cashier"])
                if pay:
                    order = order_services.Order.objects.get(pk=created.pk)
                    add_payment(order.pk, order.total_amount, "CASH" if days_ago % 2 else "CARD", staff["cashier"])
            if days_ago:
                order_services.Order.objects.filter(pk=created.pk).update(completed_at=now - timedelta(days=days_ago) + timedelta(hours=1))
            return order_services.Order.objects.get(pk=created.pk)

        # Completed orders across the last days for charts and reports.
        osh = menu_items["Osh (Plov)"]
        samsa = menu_items["Tandir Samsa"]
        tea = menu_items["Green Tea Pot"]
        shashlik = menu_items["Beef Shashlik"]
        lagman = menu_items["Kovurma Lagman"]
        salad = menu_items["Achichuk Salad"]

        completed_1 = make_order(
            [{"menu_item": osh.id, "quantity": 2}, {"menu_item": tea.id, "quantity": 1}, {"menu_item": samsa.id, "quantity": 2}],
            order_type="DINE_IN", table=tables["1"], customer_user=customer, is_staff=False, days_ago=2,
        )
        completed_2 = make_order(
            [{"menu_item": shashlik.id, "quantity": 3}, {"menu_item": salad.id, "quantity": 1}, {"menu_item": tea.id, "quantity": 1}],
            order_type="DINE_IN", table=tables["4"], customer_user=customer, is_staff=False, days_ago=1,
        )
        make_order(
            [{"menu_item": lagman.id, "quantity": 1}, {"menu_item": tea.id, "quantity": 1}],
            order_type="TAKEAWAY", customer_user=customer, is_staff=False, days_ago=1,
        )
        make_order(
            [{"menu_item": osh.id, "quantity": 1}, {"menu_item": samsa.id, "quantity": 3}],
            order_type="TAKEAWAY", customer_user=customer, is_staff=False, days_ago=0,
        )
        # Active orders for the kitchen and waiter screens.
        make_order(
            [{"menu_item": osh.id, "quantity": 1}, {"menu_item": shashlik.id, "quantity": 2}, {"menu_item": tea.id, "quantity": 1}],
            order_type="DINE_IN", table=tables["2"], customer_user=customer, is_staff=False, final_status="ACCEPTED",
        )
        make_order(
            [{"menu_item": lagman.id, "quantity": 2}],
            order_type="TAKEAWAY", customer_user=customer, is_staff=False, final_status="NEW",
        )
        make_order(
            [{"menu_item": shashlik.id, "quantity": 1}, {"menu_item": salad.id, "quantity": 1}],
            order_type="DINE_IN", table=tables["8"], customer_user=customer, is_staff=False, final_status="PREPARING",
        )

        # Reviews on completed orders.
        try:
            create_review(customer, completed_1.id, 5, "The best plov in Tashkent! Very tasty and fresh.", osh.id)
            create_review(customer, completed_1.id, 4, "Samsa was crispy and hot.", samsa.id)
            create_review(customer, completed_2.id, 5, "Cozy place, great service and amazing shashlik.", None)
        except Exception:
            pass

        # Reservations: one confirmed in the future, one pending.
        try:
            table5 = tables["5"]
            table7 = tables["7"]
            res1 = create_reservation(
                restaurant, table=table5, customer_name=customer.full_name, customer_phone=customer.phone,
                guests=4, date=today + timedelta(days=1), start_time=timezone.localtime().replace(hour=19, minute=0, second=0, microsecond=0).time(),
                end_time=timezone.localtime().replace(hour=21, minute=0, second=0, microsecond=0).time(),
                note="Birthday dinner", actor=staff["waiter"], is_staff=True, user=customer,
            )
            if res1.status == Reservation.Status.CONFIRMED:
                pass
            create_reservation(
                restaurant, table=table7, customer_name=customer.full_name, customer_phone=customer.phone,
                guests=8, date=today + timedelta(days=2), start_time=timezone.localtime().replace(hour=18, minute=0, second=0, microsecond=0).time(),
                end_time=timezone.localtime().replace(hour=20, minute=0, second=0, microsecond=0).time(),
                note="Family celebration", actor=customer, is_staff=False, user=customer,
            )
        except Exception as exc:  # keep seeding resilient when the date is late in the day
            self.stderr.write(f"Reservation demo skipped: {exc}")
