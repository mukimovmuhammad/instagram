from django.db import models
from accounts.models import CustomUser


class Chat(models.Model):
    user_one = models.ForeignKey(CustomUser,on_delete=models.CASCADE,related_name="chats_one")
    user_two = models.ForeignKey(CustomUser,on_delete=models.CASCADE,related_name="chats_two")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user_one", "user_two"],name="unique_chat"),
            models.CheckConstraint(condition=models.Q(user_one__lt=models.F("user_two")),name="ordered_chat_users")
        ]

    def __str__(self):
        return f"{self.user_one} - {self.user_two}"


class Message(models.Model):
    chat = models.ForeignKey(Chat,on_delete=models.CASCADE,related_name="messages")
    sender = models.ForeignKey(CustomUser,on_delete=models.CASCADE,related_name="sent_messages")
    text = models.TextField()
    is_read = models.BooleanField(default=False)
    is_edited = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender}: {self.text[:30]}"