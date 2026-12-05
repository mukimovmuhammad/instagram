from django.db import models
from accounts.models import CustomUser


class Notification(models.Model):

    TYPES = [
        ('follow', 'Follow'),
        ('like', 'Like'),
        ('comment', 'Comment'),
        ('message', 'Message'),
    ]

    recipient = models.ForeignKey(CustomUser,on_delete=models.CASCADE,related_name='notifications')

    actor = models.ForeignKey(CustomUser,on_delete=models.CASCADE,related_name='sent_notifications')

    kind = models.CharField(max_length=20,choices=TYPES)

    target_id = models.PositiveIntegerField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.actor} - {self.kind}"