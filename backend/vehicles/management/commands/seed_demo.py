import random
from datetime import time

from django.core.management.base import BaseCommand

from vehicles.models import Vehicle
from visits.models import Visit

QUITO_LAT, QUITO_LON = -0.180653, -78.467838


def _spread(lat, lon, seed, factor=0.001):
    rng = random.Random(seed)
    return round(lat + rng.uniform(-0.08, 0.08), 6), round(lon + rng.uniform(-0.08, 0.08), 6)


class Command(BaseCommand):
    help = "Crea 100 vehículos y 1000 visitas de demostración con datos únicos."

    def add_arguments(self, parser):
        parser.add_argument("--vehicles", type=int, default=100)
        parser.add_argument("--visits", type=int, default=1000)

    def handle(self, *args, **options):
        vehicle_count = options["vehicles"]
        visit_count = options["visits"]

        created_vehicles = 0
        for i in range(1, vehicle_count + 1):
            lat, lon = _spread(QUITO_LAT, QUITO_LON, i)
            name = f"Vehículo {i:03d}"
            if Vehicle.objects.filter(name=name).exists():
                continue
            Vehicle.objects.create(
                name=name,
                capacity_kg=round(random.uniform(500, 2000), 1),
                capacity_l=round(random.uniform(500, 2000), 1),
                average_speed_kmh=round(random.uniform(30, 60), 1),
                latitude=lat,
                longitude=lon,
                work_start=time(8, 0),
                work_end=time(18, 0),
                lunch_start=time(13, 0),
                lunch_end=time(14, 0),
            )
            created_vehicles += 1

        created_visits = 0
        for i in range(1, visit_count + 1):
            lat, lon = _spread(QUITO_LAT, QUITO_LON, i, seed_offset=10_000)
            name = f"Visita {i:04d}"
            if Visit.objects.filter(name=name).exists():
                continue
            Visit.objects.create(
                name=name,
                address=f"Av. de muestra {i}",
                latitude=lat,
                longitude=lon,
                service_time_minutes=random.randint(5, 20),
                priority=random.randint(1, 5),
                weight_kg=round(random.uniform(0, 150), 1),
                volume_l=round(random.uniform(0, 200), 1),
            )
            created_visits += 1

        self.stdout.write(
            self.style.SUCCESS(f"Vehículos creados: {created_vehicles} · Visitas creadas: {created_visits}")
        )
