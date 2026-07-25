"""
Business logic for placing orders.

This module knows nothing about HTTP, request objects, or DRF -- it takes
plain Python values in and returns an Order model instance. That's what
makes it unit-testable without spinning up a client or a real request,
and reusable from anywhere (API view, admin action, management command,
Celery task) without duplicating the logic.

Views MUST stay thin and simply call into this module. Business logic does
NOT belong in views.py -- see the assessment/refactor doc that motivated
this project structure.
"""

import logging
from decimal import Decimal

from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction

from coupons.models import Coupon
from products.models import Product

from .exceptions import InventoryError, OrderValidationError
from .models import Order, OrderItem

logger = logging.getLogger(__name__)


def calculate_total(items, coupon_code=None):
    """
    items: list of {'product_id': int, 'quantity': int}
    Returns (total: Decimal, validated_items: list of {'product': Product, 'quantity': int, 'unit_price': Decimal})

    Raises OrderValidationError for bad input, InventoryError for insufficient stock.
    """
    if not items:
        raise OrderValidationError('At least one item is required')

    total = 0
    validated_items = []

    for entry in items:
        product_id = entry.get('product_id')
        quantity = entry.get('quantity')

        if not product_id or not quantity or quantity <= 0:
            raise OrderValidationError(f'Invalid item entry: {entry}')

        try:
            product = Product.objects.get(pk=product_id)
        except Product.DoesNotExist:
            raise OrderValidationError(f'Unknown product {product_id}')

        if product.stock < quantity:
            raise InventoryError(f'Insufficient stock for "{product.name}" (have {product.stock}, need {quantity})')

        total += product.price * quantity
        validated_items.append({'product': product, 'quantity': quantity, 'unit_price': product.price})

    if coupon_code:
        try:
            coupon = Coupon.objects.get(code=coupon_code, active=True)
            total = total * (1 - Decimal(coupon.discount_percent) / Decimal(100))
        except Coupon.DoesNotExist:
            raise OrderValidationError(f'Invalid or inactive coupon code "{coupon_code}"')

    return total, validated_items


@transaction.atomic
def place_order(user, items, coupon_code=None):
    """
    Validates items/coupon, reserves stock, and creates the Order + OrderItems
    in a single transaction: either the whole thing commits, or none of it
    does. Stock is only decremented once we're inside the transaction and
    know the order will actually be created.
    """
    total, validated_items = calculate_total(items, coupon_code)

    order = Order.objects.create(user=user, total=total, coupon_code=coupon_code or '')

    for item in validated_items:
        product = item['product']
        OrderItem.objects.create(
            order=order,
            product=product,
            quantity=item['quantity'],
            unit_price=item['unit_price'],
        )
        # Reserve stock as part of the same transaction.
        product.stock -= item['quantity']
        product.save(update_fields=['stock'])

    order.status = Order.Status.CONFIRMED
    order.save(update_fields=['status'])

    # Confirmation email is best-effort and deliberately outside the
    # transaction's success/failure path: a flaky SMTP server must not be
    # able to roll back a paid, stock-reserved order.
    _send_confirmation_email(order)

    return order


def _send_confirmation_email(order):
    try:
        send_mail(
            subject=f'Order #{order.pk} confirmed',
            message=f'Your order total is ${order.total}',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[order.user.email],
            fail_silently=False,
        )
    except Exception:
        # Logged, not raised: the order itself already succeeded.
        logger.exception('Order %s placed, confirmation email failed', order.pk)
