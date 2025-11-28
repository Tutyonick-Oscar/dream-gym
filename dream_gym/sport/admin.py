from django.contrib import admin
from .models import Member, Contribution, Debt

@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone_number', 'join_date', 'active')
    search_fields = ('name', 'phone_number')
    list_filter = ('active', 'join_date')

@admin.register(Contribution)
class ContributionAdmin(admin.ModelAdmin):
    list_display = ('member', 'amount', 'date_paid')
    search_fields = ('member__name',)
    list_filter = ('date_paid',)

@admin.register(Debt)
class DebtAdmin(admin.ModelAdmin):
    list_display = ('member', 'amount', 'week_of_year', 'year', 'is_paid')
    search_fields = ('member__name',)
    list_filter = ('is_paid', 'year', 'week_of_year')
    list_editable = ('is_paid',)
