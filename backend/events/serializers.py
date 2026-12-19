
from rest_framework import serializers

from .models import Category, Event


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "description",
            "is_active",
        ]
        read_only_fields = ["id"]


class EventSerializer(serializers.ModelSerializer):
    organizer_email = serializers.SerializerMethodField(
        allow_null=True,
    )

    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
    )

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "description",
            "organizer",
            "organizer_email",
            "category",
            "category_name",
            "venue",
            "location",
            "start_datetime",
            "end_datetime",
            "capacity",
            "status",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "organizer",
            "is_active",
            "created_at",
            "updated_at",
        ]

    def get_organizer_email(self, obj):
        request = self.context.get("request")
        if request is None:
            return None

        user = request.user

        if not user.is_authenticated:
            return None

        if user.role == "ADMIN" or obj.organizer_id == user.id:
            return obj.organizer.email

        return None

    def validate_capacity(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Event capacity must be greater than zero."
            )
        return value

    def validate_category(self, value):
        if not value.is_active:
            raise serializers.ValidationError(
                "Cannot assign an inactive category to an event."
            )
        return value

    def validate(self, attrs):
        start_datetime = attrs.get(
            "start_datetime",
            getattr(self.instance, "start_datetime", None),
        )

        end_datetime = attrs.get(
            "end_datetime",
            getattr(self.instance, "end_datetime", None),
        )

        if (
            start_datetime
            and end_datetime
            and end_datetime <= start_datetime
        ):
            raise serializers.ValidationError({
                "end_datetime": "Event end time must be after start time."
            })

        return attrs

    def validate_status(self, value):
        # New events must always start as drafts.
        if self.instance is None:
            if value != Event.Status.DRAFT:
                raise serializers.ValidationError(
                    "New events must be created with DRAFT status."
                )
            return value

        current_status = self.instance.status

        # Allow submitting the existing status without a transition.
        if value == current_status:
            return value

        allowed_transitions = {
            Event.Status.DRAFT: [
                Event.Status.PUBLISHED,
                Event.Status.CANCELLED,
            ],
            Event.Status.PUBLISHED: [
                Event.Status.CANCELLED,
                Event.Status.COMPLETED,
            ],
            Event.Status.CANCELLED: [],
            Event.Status.COMPLETED: [],
        }

        if value not in allowed_transitions[current_status]:
            raise serializers.ValidationError(
                f"Cannot transition event from {current_status} to {value}."
            )

        return value
