from django.db import models
from CreateUser.models import User


class CfAccount(models.Model):
    user = models.ForeignKey(User,on_delete=models.CASCADE,related_name="cf_accounts")
    handle = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "handle"],name="unique_cf_handle_per_candidate")]

    def __str__(self):
        return f"{self.email} - {self.handle}"