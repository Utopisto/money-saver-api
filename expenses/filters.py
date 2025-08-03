import django_filters
from .models import Transaction

class TransactionFilter(django_filters.FilterSet):
    """
    Класс для фильтрации транзакций.
    """
    start_date = django_filters.DateFilter(field_name="timestamp", lookup_expr='gte', label='Начальная дата (YYYY-MM-DD)')
    end_date = django_filters.DateFilter(field_name="timestamp", lookup_expr='lte', label='Конечная дата (YYYY-MM-DD)')
    min_amount = django_filters.NumberFilter(field_name="amount", lookup_expr='gte', label='Минимальная сумма')
    max_amount = django_filters.NumberFilter(field_name="amount", lookup_expr='lte', label='Максимальная сумма')

    class Meta:
        model = Transaction
        fields = ['category', 'start_date', 'end_date', 'min_amount', 'max_amount'] 