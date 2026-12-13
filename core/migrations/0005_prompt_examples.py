from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0004_subscription_remove_evaluations"),
    ]

    operations = [
        migrations.AddField(
            model_name="prompt",
            name="example_input",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="prompt",
            name="example_output",
            field=models.TextField(blank=True),
        ),
    ]
