from rest_framework import serializers

from .models import Visit


class VisitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Visit
        fields = [
            "id",
            "name",
            "address",
            "latitude",
            "longitude",
            "service_time_minutes",
            "priority",
            "weight_kg",
            "volume_l",
            "time_window_start",
            "time_window_end",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
