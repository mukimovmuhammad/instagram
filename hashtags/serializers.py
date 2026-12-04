from rest_framework import serializers
from .models import Hashtag
from .validators import normalize_hashtag

class HashtagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Hashtag
        fields = ["id", "name"]
        read_only_fields = ["id"]

    def validate_name(self, value):
        return normalize_hashtag(value)    