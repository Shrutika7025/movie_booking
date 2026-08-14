from django.db import models


class DailyRevenue(models.Model):
    date = models.DateField(unique=True)
    total_bookings = models.PositiveIntegerField(default=0)
    total_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    total_tickets_sold = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.date} - ₹{self.total_revenue}"