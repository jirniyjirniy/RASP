from rest_framework import serializers

from chat.models import Message
from shop.models import Product


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ["id", "name", "price", "description", "created_at"]
        read_only_fields = ["id", "created_at"]


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = [
            "id",
            "sender",
            "display_name",
            "body",
            "attachment_url",
            "attachment_name",
            "created_at",
        ]
        read_only_fields = fields


class ConversationSerializer(serializers.Serializer):
    """A room plus a small preview for the admin inbox list."""

    room = serializers.CharField()
    message_count = serializers.IntegerField()
    last_message = serializers.CharField(allow_blank=True)
    updated_at = serializers.DateTimeField(allow_null=True)