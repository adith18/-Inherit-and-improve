"""
These tests exercise orders.services directly -- no HTTP client, no
mocking of Django internals needed beyond the ORM/test DB itself. This
is the payoff of pulling business logic out of the view: the same test
that used to require standing up a full request/response cycle (or,
in the legacy codebase, wasn't written at all) is now a few lines.
"""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from coupons.models import Coupon
from products.models import Product

from .exceptions import InventoryError, OrderValidationError
from .models import Order
from .services import calculate_total, place_order

User = get_user_model()


class CalculateTotalTests(TestCase):
    def setUp(self):
        self.widget = Product.objects.create(name='Widget', price=Decimal('10.00'), stock=5)

    def test_raises_validation_error_on_empty_items(self):
        with self.assertRaises(OrderValidationError):
            calculate_total([])

    def test_raises_validation_error_on_unknown_product(self):
        with self.assertRaises(OrderValidationError):
            calculate_total([{'product_id': 9999, 'quantity': 1}])

    def test_raises_inventory_error_when_stock_insufficient(self):
        with self.assertRaises(InventoryError):
            calculate_total([{'product_id': self.widget.id, 'quantity': 10}])

    def test_calculates_total_correctly(self):
        total, items = calculate_total([{'product_id': self.widget.id, 'quantity': 2}])
        self.assertEqual(total, Decimal('20.00'))
        self.assertEqual(len(items), 1)

    def test_applies_active_coupon_discount(self):
        Coupon.objects.create(code='SAVE20', discount_percent=20, active=True)
        total, _ = calculate_total([{'product_id': self.widget.id, 'quantity': 1}], coupon_code='SAVE20')
        self.assertEqual(total, Decimal('8.00'))

    def test_rejects_inactive_coupon(self):
        Coupon.objects.create(code='EXPIRED', discount_percent=50, active=False)
        with self.assertRaises(OrderValidationError):
            calculate_total([{'product_id': self.widget.id, 'quantity': 1}], coupon_code='EXPIRED')


class PlaceOrderTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='alice', email='alice@example.com', password='pw')
        self.widget = Product.objects.create(name='Widget', price=Decimal('10.00'), stock=5)

    def test_place_order_creates_order_and_reserves_stock(self):
        order = place_order(self.user, [{'product_id': self.widget.id, 'quantity': 2}])

        self.assertEqual(order.status, Order.Status.CONFIRMED)
        self.assertEqual(order.total, Decimal('20.00'))
        self.assertEqual(order.items.count(), 1)

        self.widget.refresh_from_db()
        self.assertEqual(self.widget.stock, 3)  # 5 - 2

    def test_place_order_rolls_back_entirely_on_insufficient_stock_for_one_item(self):
        other = Product.objects.create(name='Gadget', price=Decimal('5.00'), stock=1)

        with self.assertRaises(InventoryError):
            place_order(self.user, [
                {'product_id': self.widget.id, 'quantity': 1},
                {'product_id': other.id, 'quantity': 5},  # not enough stock
            ])

        # Nothing should have been created or decremented -- the whole
        # operation is atomic.
        self.assertEqual(Order.objects.count(), 0)
        self.widget.refresh_from_db()
        self.assertEqual(self.widget.stock, 5)
