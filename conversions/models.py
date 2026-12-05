from decimal import Decimal, ROUND_HALF_UP
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction


class CurrencyConversion(models.Model):
    class Currency(models.TextChoices):
        USD = "USD", "US Dollar (USD)"
        EUR = "EUR", "Euro (EUR)"
        GBP = "GBP", "British Pound (GBP)"
        JPY = "JPY", "Japanese Yen (JPY)"
        AUD = "AUD", "Australian Dollar (AUD)"
        SGD = "SGD", "Singapore Dollar (SGD)"
        CAD = "CAD", "Canadian Dollar (CAD)"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="currency_conversions",
    )
    source_currency = models.CharField(
        max_length=3,
        choices=Currency.choices,
        default=Currency.USD,
    )
    foreign_amount = models.DecimalField(
        max_digits=14,
        decimal_places=4,
        validators=[
            MinValueValidator(Decimal("0.01"), message="Amount must be at least 0.01."),
            MaxValueValidator(
                Decimal("100000000.00"),
                message="Amount cannot exceed 100,000,000.00 per conversion.",
            ),
        ],
    )
    exchange_rate_to_php = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        validators=[
            MinValueValidator(Decimal("0.0001"), message="Exchange rate must be at least 0.0001."),
            MaxValueValidator(
                Decimal("1000000.0000"),
                message="Exchange rate exceeds maximum allowed value.",
            ),
        ],
    )
    converted_php_amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        editable=False,
        default=Decimal("0.00")
    )
    purpose_note = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def calculate_php(self):
        raw = (self.foreign_amount or Decimal("0.00")) * (
            self.exchange_rate_to_php or Decimal("0.0000")
        )
        return raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def save(self, *args, **kwargs):
        with transaction.atomic():
            self.converted_php_amount = self.calculate_php()
            super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.user.username}: {self.foreign_amount} {self.source_currency} "
            f"= ₱{self.converted_php_amount}"
        )