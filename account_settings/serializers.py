from rest_framework import serializers
from .models import UserSettings


class UserSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserSettings
        fields = ['is_private','language','theme','updated_at']
        read_only_fields = ['updated_at']