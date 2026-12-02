"""Map review request (Google + Yandex buttons a day after delivery) settings on the Sharh so'rovi singleton."""
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("reviews", "0008_review_rewards")]
    operations = [
        migrations.AddField("reviewrequestsettings", "place_enabled", models.BooleanField(default=True, verbose_name="Xaritada baholash so'rovi yoqilgan")),
        migrations.AddField("reviewrequestsettings", "place_after_hours", models.PositiveSmallIntegerField(
            default=24, validators=[MinValueValidator(2), MaxValueValidator(240)], verbose_name="Yetkazilgandan necha soat keyin")),
        migrations.AddField("reviewrequestsettings", "place_until_hours", models.PositiveSmallIntegerField(
            default=72, validators=[MinValueValidator(3), MaxValueValidator(720)], verbose_name="Necha soatgacha so'ralsin")),
        migrations.AddField("reviewrequestsettings", "place_repeat_days", models.PositiveSmallIntegerField(
            default=180, validators=[MinValueValidator(7), MaxValueValidator(3650)], verbose_name="Bir mijozga qayta so'ramaslik (kun)")),
        migrations.AddField("reviewrequestsettings", "google_review_url", models.URLField(
            blank=True, default="https://search.google.com/local/writereview?placeid=ChIJk3KlsR9frjgRpScJnyLjlR4", max_length=300, verbose_name="Google sharh havolasi")),
        migrations.AddField("reviewrequestsettings", "yandex_review_url", models.URLField(
            blank=True, default="https://yandex.uz/maps/org/131858117404/reviews/?add-review=true", max_length=300, verbose_name="Yandex sharh havolasi")),
    ]
