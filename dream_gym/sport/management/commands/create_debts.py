from django.core.management.base import BaseCommand
from django.db.models import Sum
from django.utils import timezone
import datetime
import calendar

from sport.dream_gym.sport.models import Member, Contribution, Debt
from sport.views import WEEKLY_CONTRIBUTION_TARGET # Re-use the target from views

class Command(BaseCommand):
    help = 'Automatically creates debts for members who have not fully contributed for the previous week.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting automated debt creation process...'))

        today = timezone.now().date()
        # Calculate the previous week's information
        # Go back to the Monday of the current week, then subtract 7 days to get to the Monday of the previous week.
        # Weekday 0 is Monday.
        last_monday_this_week = today - datetime.timedelta(days=today.weekday())
        previous_week_end_date = last_monday_this_week - datetime.timedelta(days=1) # Sunday of previous week
        previous_week_start_date = previous_week_end_date - datetime.timedelta(days=6) # Monday of previous week

        # Get ISO week and year for the previous week
        previous_year, previous_week_of_year = previous_week_start_date.isocalendar()[0], previous_week_start_date.isocalendar()[1]

        self.stdout.write(f"Processing for week {previous_week_of_year}, year {previous_year} (from {previous_week_start_date} to {previous_week_end_date}).")

        active_members = Member.objects.filter(active=True)

        for member in active_members:
            self.stdout.write(f"Checking member: {member.name}")

            # Calculate total contributions for the previous week
            total_contributed = member.contributions.filter(
                date_paid__date__gte=previous_week_start_date,
                date_paid__date__lte=previous_week_end_date
            ).aggregate(total=Sum('amount'))['total'] or 0

            self.stdout.write(f"  - Contributed: {total_contributed} FBU")

            if total_contributed < WEEKLY_CONTRIBUTION_TARGET:
                debt_amount = WEEKLY_CONTRIBUTION_TARGET - total_contributed
                
                # Check if a debt already exists for this member and week to avoid duplicates
                existing_debt = Debt.objects.filter(
                    member=member,
                    week_of_year=previous_week_of_year,
                    year=previous_year,
                    is_paid=False # Only consider unpaid debts as truly existing
                ).first()

                if existing_debt:
                    # Update existing debt amount if it's less than what it should be
                    # This scenario could happen if a partial payment was made, but not enough to cover the initial debt,
                    # and the debt calculation runs again. Or if the target changed.
                    # For simplicity here, we assume debt.amount represents the *remaining* debt.
                    # If an existing debt is found, we should ensure its amount is correct based on new contributions.
                    # However, the current view logic for add_contribution already subtracts from debt.amount.
                    # So, if a debt exists and is unpaid, we just ensure its current amount reflects the true remaining debt.
                    # If a new contribution comes in, it reduces debt.amount.
                    # This management command should *only* create new debts or update existing ones to the correct *initial* amount if it was somehow wrong.
                    # Given the add_contribution logic, an existing unpaid debt's 'amount' should already be correct, or reduced.
                    # So, if existing_debt.amount < debt_amount, it means the debt was partially paid but not enough, and the
                    # remaining 'debt_amount' here is the *original* debt - current total contributed.
                    # We should just make sure the `debt_amount` from the calculation is correctly reflected.

                    # Let's refine this logic: if a debt exists, it implies it was created.
                    # The `add_contribution_view` would reduce its `amount`.
                    # So here, we only *create* if no such debt exists, or ensure its amount is correct.
                    # What if the debt was created with an amount, then partially paid, so existing_debt.amount is smaller?
                    # The debt_amount calculated here is the *original* amount owed for that week.
                    # This command should not *increase* an existing debt if it was partially paid.
                    # It should only create if there's no existing one.

                    # Let's simplify: if an unpaid debt for this week/year/member exists, we don't create a new one.
                    # The `add_contribution` function handles reducing its amount.
                    # This command's job is just to *establish* the debt if it didn't exist.
                    self.stdout.write(f"  - Unpaid debt already exists for {member.name} for week {previous_week_of_year}. Not creating a new one.")
                else:
                    Debt.objects.create(
                        member=member,
                        amount=debt_amount,
                        week_of_year=previous_week_of_year,
                        year=previous_year,
                        is_paid=False
                    )
                    self.stdout.write(self.style.ERROR(f"  - Created new debt for {member.name}: {debt_amount} FBU for week {previous_week_of_year}."))
            else:
                self.stdout.write(self.style.SUCCESS(f"  - {member.name} fully contributed for week {previous_week_of_year}. No debt created."))

        self.stdout.write(self.style.SUCCESS('Automated debt creation process completed.'))
