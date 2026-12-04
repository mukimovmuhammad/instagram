from datetime import timedelta
from django.conf import settings
from django.db import models
from django.utils import timezone


class Story(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name="stories",)
    image = models.ImageField(upload_to="stories/")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def save(self, *args, **kwargs):
        now = timezone.now()
        if not self.created_at:
            self.created_at = now
        if not self.expires_at:
            self.expires_at = self.created_at + timedelta(hours=24)
        super().save(*args, **kwargs)


class PostShare(models.Model):
    shared_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name="post_shares",)
    post = models.ForeignKey("posts.Post",on_delete=models.CASCADE,related_name="shares",)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["shared_by", "post"],name="unique_post_share_per_user",)
        ]