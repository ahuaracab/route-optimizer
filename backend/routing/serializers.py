from rest_framework import serializers

from visits.serializers import VisitSerializer

from .models import Optimization, OptimizationRoute, RouteStop


class RouteStopSerializer(serializers.ModelSerializer):
    visit = VisitSerializer(read_only=True)

    class Meta:
        model = RouteStop
        fields = [
            "id",
            "sequence",
            "visit",
            "arrival_minutes",
            "departure_minutes",
            "status",
            "resolved_at",
        ]
        read_only_fields = fields


class OptimizationRouteSerializer(serializers.ModelSerializer):
    vehicle_name = serializers.CharField(source="vehicle.name", read_only=True)
    vehicle_latitude = serializers.FloatField(source="vehicle.latitude", read_only=True)
    vehicle_longitude = serializers.FloatField(source="vehicle.longitude", read_only=True)
    stops = RouteStopSerializer(many=True, read_only=True)

    class Meta:
        model = OptimizationRoute
        fields = [
            "id",
            "vehicle_id",
            "vehicle_name",
            "vehicle_latitude",
            "vehicle_longitude",
            "start_minutes",
            "end_minutes",
            "total_distance_km",
            "total_duration_minutes",
            "geometry",
            "stops",
        ]
        read_only_fields = fields


class OptimizationSerializer(serializers.ModelSerializer):
    routes = OptimizationRouteSerializer(many=True, read_only=True)

    class Meta:
        model = Optimization
        fields = [
            "id",
            "date",
            "status",
            "created_at",
            "confirmed_at",
            "completed_at",
            "routes",
        ]
        read_only_fields = fields


class CreateOptimizationSerializer(serializers.Serializer):
    date = serializers.DateField()
    vehicle_ids = serializers.ListField(child=serializers.IntegerField(), allow_empty=False)
    visit_ids = serializers.ListField(child=serializers.IntegerField(), allow_empty=False)
