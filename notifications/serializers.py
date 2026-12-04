from rest_framework import serializers
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id','actor_id','kind','target_id','is_read','created_at']


class MarkAsReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['is_read']

    def validate_is_read(self, value):
        if value is False:
            raise serializers.ValidationError("You can only mark notifications as read.")

        return value