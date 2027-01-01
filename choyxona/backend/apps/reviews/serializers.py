from rest_framework import serializers

from .models import Review


class ReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.full_name", read_only=True)
    menu_item_name = serializers.CharField(source="menu_item.name", read_only=True, default=None)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    replied_by_name = serializers.CharField(source="replied_by.full_name", read_only=True, default=None)
    order_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Review
        fields = [
            "id", "restaurant", "user", "user_name", "order", "order_id", "menu_item", "menu_item_name",
            "rating", "comment", "status", "status_display", "admin_reply", "replied_by", "replied_by_name",
            "replied_at", "created_at", "updated_at",
        ]
        read_only_fields = fields


class ReviewCreateSerializer(serializers.Serializer):
    order = serializers.IntegerField()
    menu_item = serializers.IntegerField(required=False, allow_null=True)
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")


class ReviewModerateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["PENDING", "APPROVED", "REJECTED"])


class ReviewReplySerializer(serializers.Serializer):
    reply = serializers.CharField(max_length=2000)
