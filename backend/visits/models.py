from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Visit(models.Model):
    """Destino de entrega con coordenadas, peso, volumen, ventana horaria y prioridad."""

    name = models.CharField(max_length=120)
    address = models.CharField(max_length=255, blank=True, default="")
    latitude = models.FloatField(validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.FloatField(validators=[MinValueValidator(-180), MaxValueValidator(180)])
    service_time_minutes = models.PositiveIntegerField(
        default=5,
        validators=[MinValueValidator(1)],
        help_text="Tiempo de atención en el destino (minutos).",
    )
    priority = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        help_text="Prioridad del destino (mayor = más importante).",
    )
    weight_kg = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0)],
        help_text="Peso de la carga en kg.",
    )
    volume_l = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0)],
        help_text="Volumen de la carga en litros.",
    )
    time_window_start = models.TimeField(
        null=True,
        blank=True,
        help_text="Inicio de la ventana de entrega (opcional).",
    )
    time_window_end = models.TimeField(
        null=True,
        blank=True,
        help_text="Fin de la ventana de entrega (opcional).",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name
