from django.db import models


class Prompt(models.Model):
    prompt_id = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=200)
    text = models.TextField(max_length=100000)
    version = models.PositiveIntegerField(default=1)
    active = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]


class Evaluation(models.Model):
    evaluation_id = models.CharField(max_length=64, unique=True)
    prompt = models.ForeignKey(Prompt, null=True, blank=True, on_delete=models.SET_NULL)
    prompt_name = models.CharField(max_length=200)
    prompt_version = models.PositiveIntegerField(default=1)
    test_count = models.PositiveIntegerField(default=24)
    avg_latency = models.PositiveIntegerField(default=0)
    avg_score = models.FloatField(default=0)
    status = models.CharField(max_length=20, default="completed")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class EvaluationResult(models.Model):
    evaluation = models.ForeignKey(Evaluation, related_name="results", on_delete=models.CASCADE)
    model_id = models.CharField(max_length=64)
    score = models.FloatField()
    latency = models.PositiveIntegerField()
    pass_rate = models.PositiveIntegerField()
