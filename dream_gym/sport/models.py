from django.db import models
from django.utils import timezone
import datetime

class Member(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nom du membre")
    phone_number = models.CharField(max_length=20, blank=True, null=True, verbose_name="Numéro de téléphone")
    join_date = models.DateField(default=timezone.now, verbose_name="Date d'inscription")
    active = models.BooleanField(default=True, verbose_name="Actif")

    def __str__(self):
        return self.name

    def get_current_week_contributions(self):
        today = timezone.now().date()
        start_of_week = today - datetime.timedelta(days=today.weekday())
        end_of_week = start_of_week + datetime.timedelta(days=6)
        
        return self.contributions.filter(date_paid__date__gte=start_of_week, date_paid__date__lte=end_of_week).aggregate(total=models.Sum('amount'))['total'] or 0

    def get_total_debt(self):
        return self.debts.filter(is_paid=False).aggregate(total=models.Sum('amount'))['total'] or 0

class Contribution(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='contributions', verbose_name="Membre")
    amount = models.PositiveIntegerField(verbose_name="Montant")
    date_paid = models.DateTimeField(default=timezone.now, verbose_name="Date de paiement")

    def __str__(self):
        return f"{self.amount} FBU by {self.member.name} on {self.date_paid.strftime('%Y-%m-%d')}"

class Debt(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='debts', verbose_name="Membre")
    amount = models.PositiveIntegerField(verbose_name="Montant")
    week_of_year = models.PositiveIntegerField(verbose_name="Semaine de l'année")
    year = models.PositiveIntegerField(verbose_name="Année")
    is_paid = models.BooleanField(default=False, verbose_name="Payée")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('member', 'week_of_year', 'year')
        ordering = ['-year', '-week_of_year']

    def __str__(self):
        return f"Dette de {self.amount} FBU pour {self.member.name} (Semaine {self.week_of_year}, {self.year})"
