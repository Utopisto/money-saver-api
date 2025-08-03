from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from .models import Category, Transaction, Budget

User = get_user_model()


class ExpensesAPITestCase(APITestCase):
    def setUp(self):
        """
        Настройка тестового окружения.
        Создаем двух пользователей и их данные.
        """
        self.user1 = User.objects.create_user(
            email='user1@example.com',
            password='password123'
        )
        self.client.force_authenticate(user=self.user1)
        self.category1 = Category.objects.create(user=self.user1, name='Еда')
        self.transaction1 = Transaction.objects.create(
            user=self.user1,
            category=self.category1,
            amount=100,
            description='Обед'
        )
        self.transaction1.timestamp = timezone.now() - timedelta(days=5)
        self.transaction1.save()

        self.user2 = User.objects.create_user(
            email='user2@example.com',
            password='password123'
        )
        self.category2 = Category.objects.create(user=self.user2, name='Такси')
        self.transaction2 = Transaction.objects.create(
            user=self.user2,
            category=self.category2,
            amount=300,
            description='Поездка домой'
        )

        self.list_create_url = reverse('transaction-list')
        self.statistics_url = reverse('statistics')

    def test_list_transactions_authenticated(self):
        """
        Тест: Авторизованный пользователь видит только свои транзакции.
        """
        response = self.client.get(self.list_create_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['description'], self.transaction1.description)

    def test_list_transactions_unauthenticated(self):
        """
        Тест: Неавторизованный пользователь не может видеть транзакции.
        """
        self.client.force_authenticate(user=None)
        response = self.client.get(self.list_create_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_transaction(self):
        """
        Тест: Пользователь может успешно создать транзакцию.
        """
        data = {
            'category': self.category1.id,
            'amount': '250.50',
            'description': 'Ужин'
        }
        response = self.client.post(self.list_create_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.assertTrue(Transaction.objects.filter(description='Ужин').exists())
        self.assertEqual(self.user1.transactions.count(), 2)

    def test_statistics_view(self):
        """
        Тест: Статистика правильно рассчитывается для пользователя.
        """
        Transaction.objects.create(
            user=self.user1, category=self.category1, amount=250, description='Продукты'
        )
        last_period_transaction = Transaction.objects.create(
            user=self.user1, category=self.category1, amount=500, description='Старые продукты'
        )
        last_period_transaction.timestamp = timezone.now() - timedelta(days=40)
        last_period_transaction.save()

        response = self.client.get(self.statistics_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(response.data['total_expenses'], 350)
        self.assertEqual(response.data['expenses_by_category']['Еда'], 350)
        self.assertEqual(response.data['comparison']['previous_period_total'], 500)

    def test_budget_overage_warning(self):
        """
        Тест: Предупреждение о превышении бюджета появляется при создании транзакции.
        """
        now = timezone.now()
        Budget.objects.create(
            user=self.user1, category=self.category1, amount=200, month=now.month, year=now.year
        )
        self.transaction1.delete()

        Transaction.objects.create(
            user=self.user1, category=self.category1, amount=100, description='Первый обед'
        )

        data = {
            'category': self.category1.id,
            'amount': '150.50',
            'description': 'Слишком дорогой ужин'
        }
        response = self.client.post(self.list_create_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.assertIn('warnings', response.data)
        self.assertIn('превышен на 50.50', response.data['warnings'][0])
