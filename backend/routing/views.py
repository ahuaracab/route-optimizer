from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from vehicles.models import Vehicle
from visits.models import Visit
from visits.serializers import VisitSerializer

from .models import Optimization, OptimizationRoute, RouteStop
from .serializers import CreateOptimizationSerializer, OptimizationSerializer
from .services import available_vehicles, available_visits, busy_vehicle_ids, optimize_all, persist_optimization, unavailable_visit_ids


class OptimizationViewSet(viewsets.ModelViewSet):
    queryset = Optimization.objects.prefetch_related("routes__stops__visit", "routes__vehicle")
    serializer_class = OptimizationSerializer
    http_method_names = ["get", "post", "delete", "head", "options"]

    def create(self, request, *args, **kwargs):
        serializer = CreateOptimizationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        day = data["date"]

        vehicle_ids = data["vehicle_ids"]
        visit_ids = data["visit_ids"]

        vehicles = list(Vehicle.objects.filter(id__in=vehicle_ids))
        if len(vehicles) != len(set(vehicle_ids)):
            return Response(
                {"detail": "Uno o más ids de vehículo no existen."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        visits = list(Visit.objects.filter(id__in=visit_ids))
        if len(visits) != len(set(visit_ids)):
            return Response(
                {"detail": "Uno o más ids de visita no existen."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        busy = busy_vehicle_ids(day)
        occupied = [v.name for v in vehicles if v.id in busy]
        if occupied:
            return Response(
                {"detail": f"Vehículo(s) ocupado(s) ese día: {', '.join(occupied)}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        unavailable = unavailable_visit_ids(day)
        blocked = [v.name for v in visits if v.id in unavailable]
        if blocked:
            return Response(
                {"detail": f"Visita(s) no disponibles ese día: {', '.join(blocked)}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        vehicles_by_id = {vehicle.id: vehicle for vehicle in vehicles}
        routes, unassigned = optimize_all(vehicles, visits)
        optimization = persist_optimization(day, vehicles_by_id, routes)

        payload = OptimizationSerializer(optimization).data
        payload["unassigned_visits"] = VisitSerializer(unassigned, many=True).data
        return Response(payload, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        optimization = self.get_object()
        if optimization.status != Optimization.Status.PENDING:
            return Response(
                {"detail": "Solo se puede confirmar una optimización pendiente."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        optimization.status = Optimization.Status.CONFIRMED
        optimization.confirmed_at = timezone.now()
        optimization.save(update_fields=["status", "confirmed_at"])
        return Response(OptimizationSerializer(optimization).data)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        optimization = self.get_object()
        if optimization.status != Optimization.Status.CONFIRMED:
            return Response(
                {"detail": "Solo se puede completar una optimización confirmada."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        optimization.status = Optimization.Status.COMPLETED
        optimization.completed_at = timezone.now()
        optimization.save(update_fields=["status", "completed_at"])
        return Response(OptimizationSerializer(optimization).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        optimization = self.get_object()
        if optimization.status not in (Optimization.Status.PENDING, Optimization.Status.CONFIRMED):
            return Response(
                {"detail": "Solo se puede cancelar una optimización pendiente o confirmada."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        optimization.status = Optimization.Status.CANCELLED
        optimization.save(update_fields=["status"])
        return Response(OptimizationSerializer(optimization).data)

    @action(detail=True, methods=["post"], url_path="stops/(?P<stop_id>[0-9]+)/deliver")
    def deliver_stop(self, request, pk=None, stop_id=None):
        return self._resolve_stop(pk, stop_id, RouteStop.Status.DELIVERED)

    @action(detail=True, methods=["post"], url_path="stops/(?P<stop_id>[0-9]+)/fail")
    def fail_stop(self, request, pk=None, stop_id=None):
        return self._resolve_stop(pk, stop_id, RouteStop.Status.FAILED)

    def _resolve_stop(self, optimization_pk, stop_id, new_status):
        optimization = self.get_object()
        if optimization.status != Optimization.Status.CONFIRMED:
            return Response(
                {"detail": "Solo se pueden resolver paradas de una optimización confirmada."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        stop = RouteStop.objects.filter(pk=stop_id, route__optimization=optimization).first()
        if stop is None:
            return Response(
                {"detail": "La parada solicitada no existe en esta optimización."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if stop.status != RouteStop.Status.PENDING:
            return Response(
                {"detail": "La parada ya fue resuelta."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        stop.status = new_status
        stop.resolved_at = timezone.now()
        stop.save(update_fields=["status", "resolved_at"])
        fresh = self.get_queryset().get(pk=optimization.pk)
        return Response(OptimizationSerializer(fresh).data)


class AvailableViewSet(viewsets.GenericViewSet):
    serializer_class = OptimizationSerializer

    @action(detail=False, methods=["get"])
    def resources(self, request):
        raw_day = request.query_params.get("date")
        if not raw_day:
            return Response(
                {"detail": "El parámetro 'date' es obligatorio (YYYY-MM-DD)."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            from datetime import date

            day = date.fromisoformat(raw_day)
        except ValueError:
            return Response(
                {"detail": "Formato de fecha inválido. Use YYYY-MM-DD."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        from vehicles.serializers import VehicleSerializer

        return Response(
            {
                "vehicles": VehicleSerializer(available_vehicles(day), many=True).data,
                "visits": VisitSerializer(available_visits(day), many=True).data,
            },
            status=status.HTTP_200_OK,
        )
