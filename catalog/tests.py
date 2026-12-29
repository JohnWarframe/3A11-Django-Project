from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Product


class ProductAdminTests(TestCase):
    def test_search(self):
        Product.objects.create(name='Clavier', price=50, category='Informatique')
        Product.objects.create(name='Chaise', price=120, category='Mobilier')
        self.client.force_login(get_user_model().objects.create_superuser('boss'))
        response = self.client.get(
            reverse('admin:catalog_product_changelist'), {'q': 'Clavier'}
        )
        self.assertEqual(response.context['cl'].result_count, 1)
