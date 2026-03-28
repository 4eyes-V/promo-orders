from datetime import timedelta
from decimal import Decimal

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from orders.models import User, Category, Good, PromoCode, PromoCodeUsage


class CreateOrderAPITestCase(APITestCase):
    def setUp(self):
        self.url = reverse('create-order')

        self.user = User.objects.create(
            first_name='Ivan',
            last_name='Ivanov',
            email='123@example.com',
        )

        self.category = Category.objects.create(name='Food')
        self.other_category = Category.objects.create(name='Electronics')

        self.apple = Good.objects.create(
            name='Apple',
            price=Decimal('100.00'),
            category=self.category,
            is_excluded_from_promos=False,
        )

        self.banana = Good.objects.create(
            name='Banana',
            price=Decimal('50.00'),
            category=self.category,
            is_excluded_from_promos=False,
        )

        self.laptop = Good.objects.create(
            name='Laptop',
            price=Decimal('1000.00'),
            category=self.other_category,
            is_excluded_from_promos=False,
        )

        self.promo_code = PromoCode.objects.create(
            code='TEST10',
            discount=Decimal('0.10'),
            expires_at=timezone.now() + timedelta(days=1),
            max_usages=5,
            used_count=0,
            category=self.category,
        )


    def test_create_order_without_promo_code(self):
        payload = {
            'user_id': self.user.id,
            'goods': [
                {
                    'good_id': self.apple.id,
                    'quantity': 2,
                },
                {
                    'good_id': self.banana.id,
                    'quantity': 1,
                },
            ],
        }

        response = self.client.post(self.url, data=payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['user_id'], self.user.id)
        self.assertEqual(Decimal(response.data['price']), Decimal('250.00'))
        self.assertEqual(Decimal(response.data['discount']), Decimal('0.00'))
        self.assertEqual(Decimal(response.data['total']), Decimal('250.00'))
        self.assertEqual(len(response.data['goods']), 2)


    def test_create_order_with_promo_code(self):
        payload = {
            'user_id': self.user.id,
            'goods': [
                {
                    'good_id': self.apple.id,
                    'quantity': 2,
                },
                {
                    'good_id': self.laptop.id,
                    'quantity': 1,
                },
            ],
            'promo_code': self.promo_code.code,
        }

        response = self.client.post(self.url, data=payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Decimal(response.data['price']), Decimal('1200.00'))
        self.assertEqual(Decimal(response.data['discount']), Decimal('20.00'))
        self.assertEqual(Decimal(response.data['total']), Decimal('1180.00'))


    def test_create_order_with_already_used_promo_code(self):
        payload = {
            'user_id': self.user.id,
            'goods': [
                {
                    'good_id': self.apple.id,
                    'quantity': 1,
                }
            ],
            'promo_code': self.promo_code.code,
        }

        first_response = self.client.post(self.url, data=payload, format='json')
        self.assertEqual(first_response.status_code, status.HTTP_201_CREATED)

        second_response = self.client.post(self.url, data=payload, format='json')

        self.assertEqual(second_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('already used', second_response.data['detail'].lower())


    def test_create_order_with_expired_promo_code(self):
        self.promo_code.expires_at = timezone.now() - timedelta(days=1)
        self.promo_code.save()

        payload = {
            'user_id': self.user.id,
            'goods': [
                {
                    'good_id': self.apple.id,
                    'quantity': 1,
                }
            ],
            'promo_code': self.promo_code.code,
        }

        response = self.client.post(self.url, data=payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('expired', response.data['detail'].lower())