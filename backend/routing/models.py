from django.db import models

from vehicles.models import Vehicle
from visits.models import Visit


class Optimization(models.Model):
    """Optimización planificada: un conjunto de rutas para un día concreto."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente"
        CONFIRMED = "confirmed", "Confirmada"
        COMPLETED = "completed", "Completada"
        CANCELLED = "cancelled", "Cancelada"

    date = models.DateField(help_text="Día planificado para las rutas.")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Optimización {self.pk} ({self.date.isoformat()})"


class OptimizationRoute(models.Model):
    """Ruta planificada de un vehículo dentro de una optimización."""

    optimization = models.ForeignKey(Optimization, on_delete=models.CASCADE, related_name="routes")
    vehicle = models.ForeignKey(Vehicle, on_delete=models.PROTECT, related_name="optimization_routes")
    start_minutes = models.PositiveIntegerField(default=0, help_text="Hora de salida del depósito (min desde 00:00).")
    end_minutes = models.PositiveIntegerField(default=0, help_text="Hora estimada de fin (min desde 00:00).")
    total_distance_km = models.FloatField(default=0.0)
    total_duration_minutes = models.FloatField(default=0.0)
    geometry = models.JSONField(
        null=True,
        blank=True,
        help_text="Polilínea [lat, lon] siguiendo las calles desde el depósito por las paradas.",
    )

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"Ruta de {self.vehicle.name}"


class RouteStop(models.Model):
    """Parada planificada: entrega de una visita dentro de una ruta."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente"
        DELIVERED = "delivered", "Entregada"
        FAILED = "failed", "Fallida"

    route = models.ForeignKey(OptimizationRoute, on_delete=models.CASCADE, related_name="stops")
    visit = models.ForeignKey(Visit, on_delete=models.PROTECT, related_name="route_stops")
    sequence = models.PositiveIntegerField()
    arrival_minutes = models.PositiveIntegerField(default=0, help_text="Hora planificada de llegada (min desde 00:00).")
    departure_minutes = models.PositiveIntegerField(default=0, help_text="Hora planificada de salida (min desde 00:00).")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["sequence"]

    def __str__(self):
        return f"#{self.sequence} {self.visit.name}"
