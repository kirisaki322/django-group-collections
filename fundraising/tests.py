from datetime import timedelta
from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from rest_framework.test import APITestCase

from .models import Collect, Payment


class FundraisingAPITests(APITestCase):
    @classmethod
    def setUpClass(cls):
        media = TemporaryDirectory()
        cls.addClassCleanup(media.cleanup)
        settings = override_settings(MEDIA_ROOT=media.name)
        settings.enable()
        cls.addClassCleanup(settings.disable)
        super().setUpClass()

    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.author = users.create_user(username='owner', password='example-test-password')
        cls.donor = users.create_user(username='donor', first_name='Анна', last_name='Иванова')
        cls.other = users.create_user(username='other')

    def create_collect(self):
        image = BytesIO()
        Image.new('RGB', (4, 4), 'green').save(image, format='PNG')
        response = self.client.post(reverse('collect-list'), {
            'title': 'Подарок коллеге', 'description': 'Сбор на подарок', 'occasion': 'birthday',
            'cover': SimpleUploadedFile('cover.png', image.getvalue(), content_type='image/png'),
            'ends_at': (timezone.now() + timedelta(days=5)).isoformat(),
        }, format='multipart')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertIsNone(response.data['target_amount'])
        self.assertEqual(response.data['collected_amount'], '0.00')
        return response.data['id']

    def test_jwt_collection_crud_and_ownership(self):
        token = self.client.post(reverse('token'), {
            'username': self.author.username, 'password': 'example-test-password',
        }, format='json')
        self.assertEqual(token.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token.data["access"]}')
        collect_id = self.create_collect()
        url = reverse('collect-detail', args=[collect_id])
        self.assertEqual(self.client.patch(url, {'target_amount': '1000.00'}, format='json').status_code, 200)
        self.client.credentials()
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get(reverse('collect-list')).data['count'], 1)
        self.assertEqual(self.client.delete(url).status_code, 401)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.client.force_authenticate(self.author)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_payment_crud_feed_and_live_totals(self):
        self.client.force_authenticate(self.author)
        collect_id = self.create_collect()
        list_url = reverse('payment-list')
        self.client.force_authenticate(self.donor)
        first = self.client.post(list_url, {'collect': collect_id, 'amount': '25.10'}, format='json')
        self.assertEqual(first.status_code, 201, first.data)
        self.assertEqual(self.client.post(list_url, {'collect': collect_id, 'amount': '10.05'}, format='json').status_code, 201)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.post(list_url, {'collect': collect_id, 'amount': '5.00'}, format='json').status_code, 201)
        payment_url = reverse('payment-detail', args=[first.data['id']])
        self.assertEqual(self.client.get(payment_url).status_code, 200)
        self.assertEqual(self.client.patch(payment_url, {'amount': '100.00'}, format='json').status_code, 403)
        detail_url = reverse('collect-detail', args=[collect_id])
        detail = self.client.get(detail_url).data
        self.assertEqual(detail['donor_count'], 2)
        self.assertEqual(detail['collected_amount'], '40.15')
        self.assertEqual(detail['payments'][-1]['donor_name'], 'Анна Иванова')
        self.assertIn('created_at', detail['payments'][0])
        self.assertEqual(self.client.get(list_url, {'collect': collect_id}).data['count'], 3)
        self.client.force_authenticate(self.donor)
        self.assertEqual(self.client.patch(payment_url, {'amount': '30.10'}, format='json').status_code, 200)
        self.assertEqual(self.client.get(detail_url).data['collected_amount'], '45.15')
        self.assertEqual(self.client.delete(payment_url).status_code, 204)
        self.assertEqual(self.client.get(detail_url).data['collected_amount'], '15.05')

    def test_payment_rejects_non_positive_amount_and_expired_collection(self):
        self.client.force_authenticate(self.author)
        collect_id = self.create_collect()
        url = reverse('payment-list')
        self.assertEqual(self.client.post(url, {'collect': collect_id, 'amount': '0.00'}, format='json').status_code, 400)
        Collect.objects.filter(pk=collect_id).update(ends_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.client.post(url, {'collect': collect_id, 'amount': '1.00'}, format='json').status_code, 400)
        self.assertFalse(Payment.objects.filter(collect_id=collect_id).exists())
