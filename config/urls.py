from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from django.urls import path

from core import views

urlpatterns = [
    path("", views.home, name="home"),
    path("health/", views.health, name="health"),
    path("api/state", views.state, name="api-state"),
    path("api/auth/register", views.register, name="api-register"),
    path("api/auth/login", views.login_view, name="api-login"),
    path("api/auth/logout", views.logout_view, name="api-logout"),
    path("api/billing/checkout", views.checkout, name="api-billing-checkout"),
    path("api/billing/webhook", views.stripe_webhook, name="api-billing-webhook"),
    path("api/prompts", views.create_prompt, name="api-create-prompt"),
    path("api/prompts/<str:prompt_id>/rate", views.rate_prompt, name="api-rate-prompt"),
    path("api/prompts/<str:prompt_id>", views.activate_prompt, name="api-activate-prompt"),
]

urlpatterns += staticfiles_urlpatterns()
