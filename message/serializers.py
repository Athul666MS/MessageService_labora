from rest_framework import serializers

from .models import Message


class MessageSerializer(serializers.ModelSerializer):

    class Meta:
        model = Message
        fields = (
            "id",
            "sender_id",
            "receiver_id",
            "job_id",
            "content",
            "is_read",
            "created_at",
        )

        read_only_fields = (
            "id",
            "created_at",
        )

    def validate_content(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Message content cannot be empty."
            )

        return value