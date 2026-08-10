from rest_framework import serializers

from .models import Vehicle


class VehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = [
            "id",
            "name",
            "capacity_kg",
            "capacity_l",
            "average_speed_kmh",
            "latitude",
            "longitude",
            "work_start",
            "work_end",
            "lunch_start",
            "lunch_end",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
