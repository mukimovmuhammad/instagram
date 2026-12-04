from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import CustomUser
from django.core.cache import cache
from django.contrib.auth.hashers import check_password
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True,validators=[validate_password])

    class Meta:
        model = CustomUser
        fields = ['id', 'username', 'email', 'password']
        read_only_fields = ['id']

    def validate_email(self, value):
        email = value.lower()

        if CustomUser.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("This email already exists.")
        return email

    def create(self, validated_data):
        user = CustomUser.objects.create_user(**validated_data,is_active=False)
        return user


class ConfirmEmailSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.CharField(min_length=6, max_length=6)

    def validate(self, attrs):
        email = attrs['email']
        code = attrs['code']

        user = CustomUser.objects.filter(email=email,is_active=False).first()

        if not user:
            raise serializers.ValidationError("Invalid email or code.")

        otp = cache.get(f"otp:{user.id}")

        if not otp:
            raise serializers.ValidationError("Code expired.")

        if not check_password(code, otp):
            raise serializers.ValidationError("Invalid code.")

        attrs['user'] = user
        return attrs

class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = authenticate(username=attrs['username'],password=attrs['password'])

        if user is None:
            raise serializers.ValidationError("Invalid username or password.")

        refresh = RefreshToken.for_user(user)

        return {"access": str(refresh.access_token),"refresh": str(refresh)}


from rest_framework_simplejwt.exceptions import TokenError


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def save(self):
        try:
            token = RefreshToken(self.validated_data['refresh'])

            if str(token['user_id']) != str(self.context['request'].user.id):
                raise serializers.ValidationError("Invalid token.")

            token.blacklist()

        except TokenError:
            raise serializers.ValidationError("Invalid or expired token.")