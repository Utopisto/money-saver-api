from django.shortcuts import render
from rest_framework import viewsets, status
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from django.utils import timezone
from datetime import timedelta
from django.db.models import Sum
from .models import Category, Transaction, Budget, RecurringTransaction
from .serializers import CategorySerializer, TransactionSerializer, BudgetSerializer, RecurringTransactionSerializer
from .filters import TransactionFilter


class CategoryViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = CategorySerializer

    def get_queryset(self):
        return self.request.user.categories.all()

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class TransactionViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = TransactionSerializer
    filterset_class = TransactionFilter
    search_fields = ['description']
    ordering_fields = ['timestamp', 'amount']

    def get_queryset(self):
        return self.request.user.transactions.all()

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        warnings = []
        transaction = serializer.instance
        now = transaction.timestamp

        if transaction.category:
            try:
                budget = Budget.objects.get(
                    user=request.user,
                    category=transaction.category,
                    month=now.month,
                    year=now.year
                )
                total_spent = Transaction.objects.filter(
                    user=request.user,
                    category=transaction.category,
                    timestamp__year=now.year,
                    timestamp__month=now.month
                ).aggregate(total=Sum('amount'))['total'] or 0

                if total_spent > budget.amount:
                    overage = total_spent - budget.amount
                    warnings.append(
                        f"Внимание: бюджет по категории '{transaction.category.name}' превышен на {overage}."
                    )
            except Budget.DoesNotExist:
                pass

        try:
            overall_budget = Budget.objects.get(
                user=request.user,
                category__isnull=True,
                month=now.month,
                year=now.year
            )
            total_spent_overall = Transaction.objects.filter(
                user=request.user,
                timestamp__year=now.year,
                timestamp__month=now.month
            ).aggregate(total=Sum('amount'))['total'] or 0

            if total_spent_overall > overall_budget.amount:
                overage = total_spent_overall - overall_budget.amount
                warnings.append(f"Внимание: общий месячный бюджет превышен на {overage}.")
        except Budget.DoesNotExist:
            pass

        headers = self.get_success_headers(serializer.data)
        response_data = serializer.data
        if warnings:
            response_data['warnings'] = warnings

        return Response(response_data, status=status.HTTP_201_CREATED, headers=headers)


class BudgetViewSet(viewsets.ModelViewSet):
    """
    Представление для управления бюджетами пользователя.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = BudgetSerializer

    def get_queryset(self):
        return self.request.user.budgets.all()

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class RecurringTransactionViewSet(viewsets.ModelViewSet):
    """
    Представление для управления повторяющимися транзакциями.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = RecurringTransactionSerializer

    def get_queryset(self):
        return self.request.user.recurring_transactions.all()

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class StatisticsView(APIView):
    """
    Представление для получения статистики расходов пользователя.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Возвращает статистику расходов для аутентифицированного пользователя.

        Параметры запроса (query params):
        - `start_date` (YYYY-MM-DD): Начало периода. По умолчанию - 30 дней назад.
        - `end_date` (YYYY-MM-DD): Конец периода. По умолчанию - сегодня.
        """
        try:
            end_date = timezone.now().date()
            start_date = end_date - timedelta(days=29)

            start_date_param = request.query_params.get('start_date')
            if start_date_param:
                start_date = timezone.datetime.strptime(start_date_param, '%Y-%m-%d').date()

            end_date_param = request.query_params.get('end_date')
            if end_date_param:
                end_date = timezone.datetime.strptime(end_date_param, '%Y-%m-%d').date()

            if start_date > end_date:
                return Response({"error": "start_date не может быть позже end_date"}, status=400)

        except (ValueError, TypeError):
            return Response({"error": "Неверный формат даты. Используйте YYYY-MM-DD."}, status=400)

        current_transactions = Transaction.objects.filter(
            user=request.user,
            timestamp__date__gte=start_date,
            timestamp__date__lte=end_date
        )

        total_expenses = current_transactions.aggregate(total=Sum('amount'))['total'] or 0

        expenses_by_category = current_transactions.values('category__name').annotate(
            total_amount=Sum('amount')
        ).order_by('-total_amount')

        expenses_by_category_formatted = {
            item['category__name'] if item['category__name'] else 'Без категории': item['total_amount']
            for item in expenses_by_category
        }

        period_length = (end_date - start_date).days
        prev_end_date = start_date - timedelta(days=1)
        prev_start_date = prev_end_date - timedelta(days=period_length)

        previous_transactions = Transaction.objects.filter(
            user=request.user,
            timestamp__date__gte=prev_start_date,
            timestamp__date__lte=prev_end_date
        )
        previous_total_expenses = previous_transactions.aggregate(total=Sum('amount'))['total'] or 0

        percentage_change = 0
        if previous_total_expenses > 0:
            percentage_change = ((total_expenses - previous_total_expenses) / previous_total_expenses) * 100
        elif total_expenses > 0:
            percentage_change = 100.0

        chart_labels = [item['category__name'] if item['category__name'] else 'Без категории' for item in expenses_by_category]
        chart_data_values = [item['total_amount'] for item in expenses_by_category]

        response_data = {
            'period': {
                'start_date': start_date.strftime('%Y-%m-%d'),
                'end_date': end_date.strftime('%Y-%m-%d'),
            },
            'total_expenses': total_expenses,
            'expenses_by_category': expenses_by_category_formatted,
            'comparison': {
                'previous_period_total': previous_total_expenses,
                'percentage_change': round(percentage_change, 2)
            },
            'chart_data': {
                'labels': chart_labels,
                'data': chart_data_values,
            }
        }

        return Response(response_data)
