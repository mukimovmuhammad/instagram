from rest_framework import serializers
from .models import UserProfile,Follow,Block,Report
from accounts.models import CustomUser
class UserProfileSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = UserProfile
        fields = ['user_id', 'username', 'display_name', 'bio', 'image', 'updated_at']
        read_only_fields = ['user_id', 'username', 'updated_at']


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ['id', 'username']



class FollowSerializer(serializers.ModelSerializer):
    class Meta:
        model = Follow
        fields = ['id', 'follower_id', 'following_id', 'created_at']


class BlockSerializer(serializers.ModelSerializer):
    blocked_user_id = serializers.IntegerField(source='blocked.id', read_only=True)
    blocked = serializers.PrimaryKeyRelatedField(queryset=CustomUser.objects.all(),write_only=True)

    class Meta:
        model = Block
        fields = ['blocked_user_id', 'blocked', 'created_at']



class ReportSerializer(serializers.ModelSerializer):
    reported_user_id = serializers.IntegerField(source='reported_user.id', read_only=True)

    class Meta:
        model = Report
        fields = ['id', 'reported_user_id', 'reason', 'description', 'created_at']
        read_only_fields = ['id', 'reported_user_id', 'created_at']