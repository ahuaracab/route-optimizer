from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Vehicle(models.Model):
    """Repartidor con capacidad dual (kg y litros), jornada laboral, almuerzo y depósito."""

    name = models.CharField(max_length=120)
    capacity_kg = models.FloatField(
        default=1000.0,
        validators=[MinValueValidator(0)],
        help_text="Capacidad máxima de carga en kg.",
    )
    capacity_l = models.FloatField(
        default=1000.0,
        validators=[MinValueValidator(0)],
        help_text="Capacidad máxima de carga en litros.",
    )
    average_speed_kmh = models.FloatField(
        default=40.0,
        validators=[MinValueValidator(0.1)],
        help_text="Velocidad media del vehículo en km/h.",
    )
    latitude = models.FloatField(validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.FloatField(validators=[MinValueValidator(-180), MaxValueValidator(180)])
    work_start = models.TimeField(default="08:00", help_text="Inicio de la jornada laboral.")
    work_end = models.TimeField(default="18:00", help_text="Fin de la jornada laboral.")
    lunch_start = models.TimeField(default="13:00", help_text="Inicio del almuerzo.")
    lunch_end = models.TimeField(default="14:00", help_text="Fin del almuerzo.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name
