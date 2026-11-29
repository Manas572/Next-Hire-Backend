
from django.db import models


class EmailOTP(models.Model):
    email = models.EmailField(db_index=True)
    code_hash = models.CharField(max_length=64)  
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    is_used = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)

    class Meta:
        indexes = [models.Index(fields=["email", "-created_at"])]

    def __str__(self):
        return f"{self.email} ({self.created_at:%Y-%m-%d %H:%M})"
