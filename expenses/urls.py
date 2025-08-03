from rest_framework.routers import DefaultRouter
from django.urls import path
from .views import (
    CategoryViewSet, 
    TransactionViewSet, 
    StatisticsView, 
    BudgetViewSet, 
    RecurringTransactionViewSet
)

router = DefaultRouter()
router.register(r'categories', CategoryViewSet, basename='category')
router.register(r'transactions', TransactionViewSet, basename='transaction')
router.register(r'budgets', BudgetViewSet, basename='budget')
router.register(r'recurring-transactions', RecurringTransactionViewSet, basename='recurring-transaction')

urlpatterns = router.urls

urlpatterns += [
    path('statistics/', StatisticsView.as_view(), name='statistics'),
] 