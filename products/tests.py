from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from .models import Product

User = get_user_model()


class ProductListViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='alice', email='alice@example.com', password='pw')
        self.client = APIClient()
        self.product = Product.objects.create(name='Widget', price=Decimal('12.50'), stock=4)

    def test_requires_authentication(self):
        response = self.client.get(reverse('product-list'))
        self.assertEqual(response.status_code, 403)

    def test_lists_available_products_for_authenticated_users(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get(reverse('product-list'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]['name'], 'Widget')
        self.assertEqual(response.json()[0]['price'], '12.50')
