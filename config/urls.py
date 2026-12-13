from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from django.urls import path

from core import views

urlpatterns = [
    path("", views.home, name="home"),
    path("api/state", views.state, name="api-state"),
    path("api/prompts", views.create_prompt, name="api-create-prompt"),
    path("api/prompts/<str:prompt_id>", views.activate_prompt, name="api-activate-prompt"),
    path("api/evaluate", views.evaluate, name="api-evaluate"),
    path("api/evaluations/<str:evaluation_id>", views.delete_evaluation, name="api-delete-evaluation"),
]

urlpatterns += staticfiles_urlpatterns()
