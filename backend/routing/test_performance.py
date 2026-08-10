import time

import pytest

from routing.services import optimize_route
from vehicles.models import Vehicle
from visits.models import Visit

pytestmark = pytest.mark.django_db

DEPOT_LAT, DEPOT_LON = -0.180653, -78.467838


@pytest.mark.slow
def test_optimize_route_scales_to_300_visits():
    vehicle = Vehicle.objects.create(
        name="Camión perf",
        capacity_kg=3000,
        capacity_l=3000,
        average_speed_kmh=40.0,
        latitude=DEPOT_LAT,
        longitude=DEPOT_LON,
    )
    Visit.objects.bulk_create(
        [
            Visit(
                name=f"Visita {i}",
                latitude=DEPOT_LAT + (i % 100) * 0.001,
                longitude=DEPOT_LON + (i % 50) * 0.002,
                priority=(i % 5) + 1,
                service_time_minutes=5,
                weight_kg=1.0,
                volume_l=1.0,
            )
            for i in range(300)
        ]
    )

    visits = list(Visit.objects.all())
    start = time.perf_counter()
    result = optimize_route(vehicle, visits)
    elapsed = time.perf_counter() - start

    assert len(result.stops) > 100, "la optimización time-aware debió asignar la mayoría"
    assert result.total_distance_km > 0
    assert elapsed < 2.0, f"optimize_route tardó {elapsed:.2f}s con 300 visitas"
