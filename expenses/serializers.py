from rest_framework import serializers
from .models import Category, Transaction, Budget, RecurringTransaction


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name']
        read_only_fields = ('user',)


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = ['id', 'category', 'amount', 'timestamp', 'description']
        read_only_fields = ('user',)


class BudgetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Budget
        fields = ['id', 'category', 'amount', 'month', 'year']


class RecurringTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecurringTransaction
        fields = [
            'id', 'category', 'amount', 'description', 'interval', 
            'start_date', 'end_date', 'is_active'
        ]
        read_only_fields = ('user', 'last_created_date')
