from decimal import Decimal
from django import forms
from .models import CurrencyConversion

MAX_FOREIGN_AMOUNT = Decimal("100000000.00")
MAX_EXCHANGE_RATE = Decimal("1000000.0000")

class CurrencyConversionForm(forms.ModelForm):
    class Meta:
        model = CurrencyConversion
        fields = [
            "source_currency",
            "foreign_amount",
            "exchange_rate_to_php",
            "purpose_note",
        ]
        widgets = {
            "source_currency": forms.Select(),
            "foreign_amount": forms.NumberInput(
                attrs={"step": "0.01", "min": "0.01", "placeholder": "e.g., 100.00"}
            ),
            "exchange_rate_to_php": forms.NumberInput(
                attrs={"step": "0.0001", "min": "0.0001", "placeholder": "e.g., 58.2500"}
            ),
            "purpose_note": forms.TextInput(
                attrs={"placeholder": "e.g., Family remittance or travel budget"}
            ),
        }

    def clean_foreign_amount(self):
        amount = self.cleaned_data.get("foreign_amount")
        if amount is None or amount.is_nan() or amount.is_infinite():
            raise forms.ValidationError("Enter a valid numeric amount.")
        if amount <= Decimal("0"):
            raise forms.ValidationError("Foreign amount must be greater than zero.")
        if amount > MAX_FOREIGN_AMOUNT:
            raise forms.ValidationError(f"Amount cannot exceed {MAX_FOREIGN_AMOUNT:,.2f} per conversion.")
        return amount

    def clean_exchange_rate_to_php(self):
        rate = self.cleaned_data.get("exchange_rate_to_php")
        if rate is None or rate.is_nan() or rate.is_infinite():
            raise forms.ValidationError("Enter a valid numeric exchange rate.")
        if rate <= Decimal("0"):
            raise forms.ValidationError("Exchange rate to PHP must be greater than zero.")
        if rate > MAX_EXCHANGE_RATE:
            raise forms.ValidationError(f"Exchange rate cannot exceed {MAX_EXCHANGE_RATE:,.4f}.")
        return rate
    
    def clean_purpose_note(self):
        note = (self.cleaned_data.get("purpose_note") or "").strip()
        if len(note) > 255:
            raise forms.ValidationError("Purpose note must be 255 characters or fewer.")
        return note