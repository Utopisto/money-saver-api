from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator


class Category(models.Model):
    name = models.CharField(max_length=100)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='categories')

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        unique_together = ('user', 'name')

    def __str__(self):
        return self.name


class Transaction(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='transactions'
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        related_name='transactions'
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    timestamp = models.DateTimeField(auto_now_add=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return f'{self.description} ({self.amount})'


class Budget(models.Model):
    """
    Модель для представления бюджета пользователя.
    Бюджеты устанавливаются на месяц.
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='budgets'
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='budgets',
        null=True,
        blank=True
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Сумма бюджета"
    )
    month = models.PositiveSmallIntegerField(help_text="Месяц (от 1 до 12)")
    year = models.PositiveSmallIntegerField(help_text="Год (например, 2024)")

    class Meta:
        verbose_name = "Бюджет"
        verbose_name_plural = "Бюджеты"
        unique_together = ('user', 'category', 'month', 'year')

    def __str__(self):
        category_name = self.category.name if self.category else "Общий"
        return f"{category_name} бюджет ({self.amount}) на {self.month}/{self.year}"


class RecurringTransaction(models.Model):
    """
    Модель для повторяющихся (регулярных) транзакций.
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='recurring_transactions')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='recurring_transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    description = models.CharField(max_length=255)
    
    INTERVAL_CHOICES = [
        ('daily', 'Ежедневно'),
        ('weekly', 'Еженедельно'),
        ('monthly', 'Ежемесячно'),
    ]
    interval = models.CharField(max_length=10, choices=INTERVAL_CHOICES, default='monthly')
    
    start_date = models.DateField(help_text="Дата начала")
    end_date = models.DateField(null=True, blank=True, help_text="Дата окончания")
    last_created_date = models.DateField(null=True, blank=True, help_text="Дата последнего создания")

    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Повторяющаяся транзакция"
        verbose_name_plural = "Повторяющиеся транзакции"

    def __str__(self):
        return f"{self.description} ({self.amount}) - {self.get_interval_display()}"
