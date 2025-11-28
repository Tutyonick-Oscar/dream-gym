from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.db.models import Sum
from django.utils import timezone
import datetime
import calendar

from .sport.models import Member, Contribution, Debt
from .forms import ContributionForm

# Define the weekly contribution target
WEEKLY_CONTRIBUTION_TARGET = 2000

def get_current_week_info():
    """Returns the current year and ISO week number."""
    today = timezone.now().date()
    # isocalendar returns (year, week, weekday). We need year and week.
    return today.year, today.isocalendar()[1]

def member_list_view(request):
    members = Member.objects.filter(active=True).order_by('name')
    current_year, current_week = get_current_week_info()

    member_data = []
    for member in members:
        # Get current week's contributions
        # Filter by year and ISO week number
        weekly_contributions = member.contributions.filter(
            date_paid__year=current_year,
            date_paid__iso_week_day__range=(1, 7) # To filter for the whole week, Django's week lookup is 1-indexed for Monday.
                                                  # But isocalendar[1] is the week number. Let's use it directly.
        ).filter(date_paid__iso_year=current_year, date_paid__week=current_week).aggregate(total=Sum('amount'))['total'] or 0


        # Get total outstanding debt
        total_debt = member.debts.filter(is_paid=False).aggregate(total=Sum('amount'))['total'] or 0

        member_data.append({
            'member': member,
            'weekly_contributions': weekly_contributions,
            'remaining_weekly_contribution': max(0, WEEKLY_CONTRIBUTION_TARGET - weekly_contributions),
            'total_debt': total_debt,
        })

    context = {
        'member_data': member_data,
        'current_week': current_week,
        'current_year': current_year,
        'weekly_target': WEEKLY_CONTRIBUTION_TARGET,
        'form': ContributionForm(), # For the quick add contribution form on the list page
    }
    return render(request, 'sport/member_list.html', context)

def member_detail_view(request, member_id):
    member = get_object_or_404(Member, pk=member_id)
    contributions = member.contributions.all().order_by('-date_paid')
    debts = member.debts.all().order_by('year', 'week_of_year') # Order by oldest first for display

    context = {
        'member': member,
        'contributions': contributions,
        'debts': debts,
        'weekly_target': WEEKLY_CONTRIBUTION_TARGET,
    }
    return render(request, 'sport/member_detail.html', context)

def add_contribution_view(request, member_id=None):
    member = None
    if member_id:
        member = get_object_or_404(Member, pk=member_id)
    
    if request.method == 'POST':
        form = ContributionForm(request.POST)
        if form.is_valid():
            contribution_amount = form.cleaned_data['amount']
            
            # Determine the target member. If member_id is in URL, use that member.
            # Otherwise, use the member selected from the form's dropdown.
            if member_id:
                target_member = member
            else:
                target_member = form.cleaned_data['member']
            
            # 1. Handle outstanding debts first
            remaining_amount = contribution_amount
            # Order debts by year, then week_of_year to pay oldest first
            unpaid_debts = target_member.debts.filter(is_paid=False).order_by('year', 'week_of_year')

            for debt in unpaid_debts:
                if remaining_amount <= 0:
                    break

                if remaining_amount >= debt.amount:
                    remaining_amount -= debt.amount
                    debt.is_paid = True
                    debt.save()
                else:
                    # Partially pay off the debt
                    debt.amount -= remaining_amount
                    debt.save()
                    remaining_amount = 0
            
            # 2. If any amount remains, it contributes to the current week
            if remaining_amount > 0:
                Contribution.objects.create(
                    member=target_member,
                    amount=remaining_amount,
                    date_paid=timezone.now()
                )
            
            # Redirect back to member detail if coming from there, otherwise to list
            if member_id:
                return redirect('member_detail', member_id=member_id)
            return redirect('member_list')
    else:
        # Pre-fill member if coming from detail page or a specific member's add contribution link
        initial_data = {}
        if member_id:
            initial_data['member'] = member
        form = ContributionForm(initial=initial_data)

    context = {
        'form': form,
        'member': member, # Pass member to template for context (e.g., "Add contribution for X")
    }
    return render(request, 'sport/add_contribution.html', context)

# Add a simple home view that redirects to member_list
def home_view(request):
    return redirect('sport:member_list')
