from django.contrib.auth import get_user_model
from rest_framework import serializers

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "date_joined"]
        read_only_fields = fields


class TokenPairSerializer(serializers.Serializer):
    # documents the /auth/jwt/ response
    access = serializers.CharField(read_only=True)
    refresh = serializers.CharField(read_only=True)
