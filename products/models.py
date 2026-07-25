from django.core.validators import MinValueValidator
from django.db import models


class Product(models.Model):
    """
    The only place that owns product data. Every other app (orders,
    coupons) reads product info through this model's manager -- nobody
    hand-writes SQL against this table anywhere else in the codebase.
    """
    name = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    stock = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f'{self.name} (${self.price}, stock={self.stock})'
