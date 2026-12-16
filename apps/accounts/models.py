from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Profile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    display_name = models.CharField(max_length=100, blank=True)
    time_multiplier = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=Decimal("1.00"),
        validators=[MinValueValidator(Decimal("1.00")), MaxValueValidator(Decimal("3.00"))],
        help_text="Extra time on timed mock exams, e.g. 1.25 gives 25% more time. Set by staff for students with accommodations.",
    )
    hide_from_leaderboard = models.BooleanField(
        "Hide me from leaderboards",
        default=False,
        help_text="Your username and XP won't appear on any leaderboard.",
    )
    study_reminders = models.BooleanField(
        "Email me study reminders",
        default=True,
        help_text="An occasional evening email when you have something to review, or a daily one in the month before your exam date.",
    )
    # Set at signup; the account stays inactive until the emailed link clears it.
    awaiting_verification = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.username