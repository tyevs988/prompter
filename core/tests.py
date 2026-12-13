import json

from django.test import TestCase


class PromptForgeApiTests(TestCase):
    def test_state_and_seed_library(self):
        response = self.client.get("/api/state")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertGreaterEqual(len(body["prompts"]), 14)
        self.assertTrue(all(prompt["category"] and prompt["difficulty"] for prompt in body["prompts"]))

    def test_malformed_json_and_prompt_creation(self):
        malformed = self.client.post(
            "/api/prompts",
            data="{",
            content_type="application/json",
        )
        self.assertEqual(malformed.status_code, 400)

        response = self.client.post(
            "/api/prompts",
            data=json.dumps({"name": "Django prompt", "text": "Complete this task."}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["name"], "Django prompt")

    def test_registration_and_prompt_rating(self):
        register = self.client.post(
            "/api/auth/register",
            data=json.dumps({"name": "Test User", "email": "test@example.com", "password": "secure-password"}),
            content_type="application/json",
        )
        self.assertEqual(register.status_code, 201)

        state_response = self.client.get("/api/state")
        self.assertEqual(state_response.status_code, 200)
        from .models import Prompt
        state_prompt = Prompt.objects.first()
        rating = self.client.post(
            f"/api/prompts/{state_prompt.prompt_id}/rate",
            data=json.dumps({"rating": 5}),
            content_type="application/json",
        )
        self.assertEqual(rating.status_code, 200)
        body = rating.json()
        self.assertEqual(body["rating"], 5)
        self.assertEqual(body["ratingCount"], 1)

    def test_billing_checkout_requires_configuration(self):
        self.client.post(
            "/api/auth/register",
            data=json.dumps({"name": "Billing User", "email": "billing@example.com", "password": "secure-password"}),
            content_type="application/json",
        )
        response = self.client.post(
            "/api/billing/checkout",
            data=json.dumps({"plan": "pro"}),
            content_type="application/json",
        )
        self.assertIn(response.status_code, (503, 502))
