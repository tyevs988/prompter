from django.db import models


class Prompt(models.Model):
    CATEGORY_CHOICES = [
        ("General", "General"), ("Writing", "Writing"), ("Engineering", "Engineering"),
        ("Data", "Data"), ("Productivity", "Productivity"), ("Education", "Education"),
        ("Support", "Support"), ("Product", "Product"), ("Content", "Content"),
        ("Research", "Research"),
    ]
    DIFFICULTY_CHOICES = [
        ("Beginner", "Beginner"), ("Intermediate", "Intermediate"), ("Advanced", "Advanced"),
    ]
    prompt_id = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=200)
    text = models.TextField(max_length=100000)
    version = models.PositiveIntegerField(default=1)
    active = models.BooleanField(default=False)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="General")
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default="Intermediate")
    example_input = models.TextField(blank=True)
    example_output = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]


class PromptRating(models.Model):
    prompt = models.ForeignKey(Prompt, related_name="ratings", on_delete=models.CASCADE)
    user = models.ForeignKey("auth.User", on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("prompt", "user")


class Subscription(models.Model):
    PLAN_CHOICES = [
        ("free", "Free"),
        ("pro", "Pro"),
        ("team", "Team"),
    ]
    STATUS_CHOICES = [
        ("inactive", "Inactive"),
        ("active", "Active"),
        ("past_due", "Past due"),
        ("canceled", "Canceled"),
    ]
    user = models.OneToOneField("auth.User", related_name="subscription", on_delete=models.CASCADE)
    plan = models.CharField(max_length=20, choices=PLAN_CHOICES, default="free")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="inactive")
    stripe_customer_id = models.CharField(max_length=255, blank=True)
    stripe_subscription_id = models.CharField(max_length=255, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
