from rest_framework import serializers
from .models import Chat, Message
from accounts.models import CustomUser

class ChatSerializer(serializers.ModelSerializer):
    participant_ids = serializers.SerializerMethodField()

    class Meta:
        model = Chat
        fields = ['id', 'participant_ids', 'created_at']

    def get_participant_ids(self, obj):
        return [obj.user_one_id, obj.user_two_id]


class CreateChatSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()

    def validate_user_id(self, value):
        if not CustomUser.objects.filter(id=value, is_active=True).exists():
            raise serializers.ValidationError("User not found.")

        if value == self.context['request'].user.id:
            raise serializers.ValidationError("You cannot chat with yourself.")

        return value


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ['id','chat_id','sender_id','text','created_at']
        read_only_fields = ['id','chat_id','sender_id','created_at']