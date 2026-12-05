from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import CurrencyConversion

User = get_user_model()


class CurrencyConversionTests(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(
            username="alice",
            email="alice@example.com",
            password="StrongPassword123!",
            role="CUSTOMER",
        )
        self.user_b = User.objects.create_user(
            username="bob",
            email="bob@example.com",
            password="StrongPassword123!",
            role="CUSTOMER",
        )
        self.user_c = User.objects.create_user(
            username="charlie",
            email="charlie@example.com",
            password="StrongPassword123!",
            role="CUSTOMER",
        )
        self.admin_user = User.objects.create_user(
            username="admin_user",
            email="admin@example.com",
            password="StrongPassword123!",
            role="ADMIN",
        )
        self.conversion_a = CurrencyConversion.objects.create(
            user=self.user_a,
            source_currency="USD",
            foreign_amount=Decimal("100.00"),
            exchange_rate_to_php=Decimal("58.2500"),
            purpose_note="Alice remittance",
        )

    def test_login_required_for_conversion_list(self):
        response = self.client.get(reverse("conversions:list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response["Location"])

    def test_valid_conversion_creation_redirects_and_calculates_php(self):
        self.client.force_login(self.user_a)
        response = self.client.post(
            reverse("conversions:create"),
            {
                "source_currency": "EUR",
                "foreign_amount": "50.00",
                "exchange_rate_to_php": "62.5000",
                "purpose_note": "Travel budget",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("conversions:list"))

        created = CurrencyConversion.objects.get(purpose_note="Travel budget")
        self.assertEqual(created.user, self.user_a)
        self.assertEqual(created.converted_php_amount, Decimal("3125.00"))

    def test_invalid_zero_or_negative_amount_rejected(self):
        self.client.force_login(self.user_a)
        initial_count = CurrencyConversion.objects.count()

        response = self.client.post(
            reverse("conversions:create"),
            {
                "source_currency": "USD",
                "foreign_amount": "-10.00",
                "exchange_rate_to_php": "58.0000",
                "purpose_note": "Invalid negative",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(CurrencyConversion.objects.count(), initial_count)
        self.assertContains(response, "greater than zero")

    def test_invalid_excessive_amount_rejected(self):
        self.client.force_login(self.user_a)
        response = self.client.post(
            reverse("conversions:create"),
            {
                "source_currency": "USD",
                "foreign_amount": "999999999.99",
                "exchange_rate_to_php": "58.0000",
                "purpose_note": "Too large",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "cannot exceed")

    def test_blocked_access_editing_another_users_record(self):
        self.client.force_login(self.user_b)
        response = self.client.post(
            reverse("conversions:update", kwargs={"pk": self.conversion_a.pk}),
            {
                "source_currency": "USD",
                "foreign_amount": "1.00",
                "exchange_rate_to_php": "1.0000",
                "purpose_note": "Hijacked",
            },
        )
        self.assertEqual(response.status_code, 403)
        self.conversion_a.refresh_from_db()
        self.assertEqual(self.conversion_a.purpose_note, "Alice remittance")

    def test_blocked_access_deleting_another_users_record(self):
        self.client.force_login(self.user_b)
        response = self.client.post(
            reverse("conversions:delete", kwargs={"pk": self.conversion_a.pk})
        )
        self.assertEqual(response.status_code, 403)
        self.assertTrue(CurrencyConversion.objects.filter(pk=self.conversion_a.pk).exists())

    def test_list_scoped_to_owner_for_customer(self):
        CurrencyConversion.objects.create(
            user=self.user_b,
            source_currency="SGD",
            foreign_amount=Decimal("200.00"),
            exchange_rate_to_php=Decimal("43.1000"),
            purpose_note="Bob secret note",
        )
        self.client.force_login(self.user_a)
        response = self.client.get(reverse("conversions:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Alice remittance")
        self.assertNotContains(response, "Bob secret note")

    def test_admin_can_view_all_records(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse("conversions:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Alice remittance")

    def test_nonexistent_id_returns_404(self):
        self.client.force_login(self.user_a)
        response = self.client.get(reverse("conversions:update", kwargs={"pk": 999999}))
        self.assertEqual(response.status_code, 404)