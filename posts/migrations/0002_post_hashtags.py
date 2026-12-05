from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("hashtags", "0001_initial"),
        ("posts", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="post",
            name="hashtags",
            field=models.ManyToManyField(blank=True, related_name="posts", to="hashtags.hashtag"),
        ),
    ]
