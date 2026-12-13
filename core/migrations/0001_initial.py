from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Prompt",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("prompt_id", models.CharField(max_length=64, unique=True)),
                ("name", models.CharField(max_length=200)),
                ("text", models.TextField(max_length=100000)),
                ("version", models.PositiveIntegerField(default=1)),
                ("active", models.BooleanField(default=False)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"ordering": ["-updated_at"]},
        ),
        migrations.CreateModel(
            name="Evaluation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("evaluation_id", models.CharField(max_length=64, unique=True)),
                ("prompt_name", models.CharField(max_length=200)),
                ("prompt_version", models.PositiveIntegerField(default=1)),
                ("test_count", models.PositiveIntegerField(default=24)),
                ("avg_latency", models.PositiveIntegerField(default=0)),
                ("avg_score", models.FloatField(default=0)),
                ("status", models.CharField(default="completed", max_length=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("prompt", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to="core.prompt")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="EvaluationResult",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("model_id", models.CharField(max_length=64)),
                ("score", models.FloatField()),
                ("latency", models.PositiveIntegerField()),
                ("pass_rate", models.PositiveIntegerField()),
                ("evaluation", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="results", to="core.evaluation")),
            ],
        ),
    ]
