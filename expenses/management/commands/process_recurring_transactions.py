from django.core.management.base import BaseCommand
from expenses.models import RecurringTransaction, Transaction
from django.utils import timezone
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta

class Command(BaseCommand):
    help = 'Process active recurring transactions to create new transactions if needed.'

    def handle(self, *args, **kwargs):
        today = timezone.now().date()
        recurring_transactions = RecurringTransaction.objects.filter(
            is_active=True,
            start_date__lte=today
        )

        for rt in recurring_transactions:
            if rt.end_date and rt.end_date < today:
                continue

            last_created = rt.last_created_date or rt.start_date
            next_due_date = self.get_next_due_date(last_created, rt.interval)

            while next_due_date <= today:
                if rt.end_date and rt.end_date < next_due_date:
                    break

                Transaction.objects.create(
                    user=rt.user,
                    category=rt.category,
                    amount=rt.amount,
                    description=rt.description,
                    timestamp=timezone.make_aware(
                        timezone.datetime.combine(next_due_date, timezone.now().time())
                    )
                )
                self.stdout.write(self.style.SUCCESS(
                    f"Created transaction for '{rt.description}' for user {rt.user.email} on {next_due_date}"
                ))

                rt.last_created_date = next_due_date
                rt.save()

                next_due_date = self.get_next_due_date(next_due_date, rt.interval)
        
        self.stdout.write(self.style.SUCCESS('Finished processing recurring transactions.'))

    def get_next_due_date(self, last_date, interval):
        if interval == 'daily':
            return last_date + timedelta(days=1)
        elif interval == 'weekly':
            return last_date + timedelta(weeks=1)
        elif interval == 'monthly':
            return last_date + relativedelta(months=1)
        return last_date 