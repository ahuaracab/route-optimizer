import math
from datetime import time

import pytest

from routing.services import optimize_all, optimize_route
from vehicles.models import Vehicle
from visits.models import Visit

# Depósito de prueba (norte de Quito)
DEPOT_LAT, DEPOT_LON = -0.180653, -78.467838


def make_vehicle(
    capacity_kg=1000.0,
    capacity_l=1000.0,
    speed=40.0,
    vehicle_id=None,
    work_start=time(8, 0),
    work_end=time(18, 0),
    lunch_start=time(13, 0),
    lunch_end=time(14, 0),
    **kwargs,
):
    return Vehicle(
        id=vehicle_id,
        name=kwargs.get("name", "Camión 1"),
        capacity_kg=capacity_kg,
        capacity_l=capacity_l,
        average_speed_kmh=speed,
        latitude=DEPOT_LAT,
        longitude=DEPOT_LON,
        work_start=work_start,
        work_end=work_end,
        lunch_start=lunch_start,
        lunch_end=lunch_end,
    )


def make_visit(
    name,
    lat,
    lon,
    priority=1,
    service_time_minutes=5,
    visit_id=None,
    weight_kg=1.0,
    volume_l=1.0,
    time_window_start=None,
    time_window_end=None,
):
    return Visit(
        id=visit_id,
        name=name,
        latitude=lat,
        longitude=lon,
        priority=priority,
        service_time_minutes=service_time_minutes,
        weight_kg=weight_kg,
        volume_l=volume_l,
        time_window_start=time_window_start,
        time_window_end=time_window_end,
    )


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


class TestOptimizeRouteSelection:
    def test_selects_highest_priority_visits_within_capacity(self):
        vehicle = make_vehicle(capacity_kg=2, capacity_l=2)
        visits = [
            make_visit("baja", DEPOT_LAT + 0.01, DEPOT_LON, priority=1, visit_id=1),
            make_visit("media", DEPOT_LAT + 0.02, DEPOT_LON, priority=2, visit_id=2),
            make_visit("alta", DEPOT_LAT + 0.03, DEPOT_LON, priority=3, visit_id=3),
        ]

        result = optimize_route(vehicle, visits)

        selected_names = {stop.visit.name for stop in result.stops}
        assert selected_names == {"alta", "media"}
        assert [stop.visit.name for stop in result.stops] == ["media", "alta"]

    def test_empty_visits_returns_empty_route(self):
        result = optimize_route(make_vehicle(), [])

        assert result.stops == []
        assert result.total_distance_km == 0.0
        assert result.total_duration_minutes == 0.0

    def test_does_not_exceed_capacity_when_more_visits(self):
        vehicle = make_vehicle(capacity_kg=1, capacity_l=1)
        visits = [make_visit(f"v{i}", DEPOT_LAT + 0.001 * i, DEPOT_LON, visit_id=i) for i in range(1, 5)]

        result = optimize_route(vehicle, visits)

        assert len(result.stops) == 1

    def test_cannot_exceed_kg_limit(self):
        vehicle = make_vehicle(capacity_kg=10, capacity_l=1000)
        visits = [
            make_visit("pesada", DEPOT_LAT + 0.001, DEPOT_LON, weight_kg=8, volume_l=1, visit_id=1),
            make_visit("liviana", DEPOT_LAT + 0.002, DEPOT_LON, weight_kg=5, volume_l=1, visit_id=2),
        ]

        result = optimize_route(vehicle, visits)

        selected_kg = sum(s.visit.weight_kg for s in result.stops)
        assert selected_kg <= 10.0 + 1e-9
        assert {s.visit.name for s in result.stops} == {"pesada"}

    def test_cannot_exceed_liter_limit(self):
        vehicle = make_vehicle(capacity_kg=1000, capacity_l=10)
        visits = [
            make_visit("voluminosa", DEPOT_LAT + 0.001, DEPOT_LON, weight_kg=1, volume_l=8, visit_id=1),
            make_visit("chica", DEPOT_LAT + 0.002, DEPOT_LON, weight_kg=1, volume_l=5, visit_id=2),
        ]

        result = optimize_route(vehicle, visits)

        selected_l = sum(s.visit.volume_l for s in result.stops)
        assert selected_l <= 10.0 + 1e-9
        assert {s.visit.name for s in result.stops} == {"voluminosa"}


class TestOptimizeRouteOrdering:
    def test_orders_stops_nearest_neighbor_from_depot(self):
        vehicle = make_vehicle(capacity_kg=3, capacity_l=3)
        cerca = make_visit("cerca", DEPOT_LAT + 0.0001, DEPOT_LON, visit_id=1)
        lejos = make_visit("lejos", DEPOT_LAT + 0.15, DEPOT_LON, visit_id=2)
        medio = make_visit("medio", DEPOT_LAT + 0.05, DEPOT_LON, visit_id=3)

        result = optimize_route(vehicle, [lejos, medio, cerca])

        assert [stop.visit.name for stop in result.stops] == ["cerca", "medio", "lejos"]

    def test_tie_breaks_by_lower_id_when_equidistant(self):
        vehicle = make_vehicle(capacity_kg=2, capacity_l=2)
        v1 = make_visit("v1", DEPOT_LAT, DEPOT_LON + 0.1, visit_id=1)
        v2 = make_visit("v2", DEPOT_LAT, DEPOT_LON + 0.1, visit_id=2)

        result = optimize_route(vehicle, [v2, v1])

        assert [stop.visit.name for stop in result.stops] == ["v1", "v2"]

    def test_route_is_deterministic(self):
        vehicle = make_vehicle(capacity_kg=4, capacity_l=4)
        visits = [
            make_visit(f"v{i}", DEPOT_LAT + 0.001 * i, DEPOT_LON + 0.001 * i, visit_id=i) for i in range(1, 5)
        ]

        result_a = optimize_route(vehicle, visits)
        result_b = optimize_route(vehicle, visits)

        assert [stop.visit.id for stop in result_a.stops] == [stop.visit.id for stop in result_b.stops]


class TestOptimizeRouteTiming:
    def test_waits_for_time_window_start(self):
        vehicle = make_vehicle()
        visit = make_visit(
            "lejos",
            DEPOT_LAT + 0.05,
            DEPOT_LON,
            service_time_minutes=5,
            time_window_start=time(16, 0),
            time_window_end=time(17, 0),
            visit_id=1,
        )

        result = optimize_route(vehicle, [visit])

        assert result.stops[0].arrival_minutes == 16 * 60

    def test_skips_visit_when_window_closed(self):
        vehicle = make_vehicle()
        visit = make_visit(
            "incompatible",
            DEPOT_LAT + 0.05,
            DEPOT_LON,
            time_window_start=time(0, 0),
            time_window_end=time(1, 0),
            visit_id=1,
        )

        result = optimize_route(vehicle, [visit])

        assert result.stops == []

    def test_shifts_service_to_lunch_end_when_overlapping(self):
        vehicle = make_vehicle(work_start=time(13, 0))
        visit = make_visit(
            "almuerzo",
            DEPOT_LAT + 0.0001,
            DEPOT_LON,
            service_time_minutes=30,
            visit_id=1,
        )

        result = optimize_route(vehicle, [visit])

        arrival = result.stops[0].arrival_minutes
        assert arrival == 14 * 60

    def test_skips_visit_when_outside_work_schedule(self):
        vehicle = make_vehicle(work_start=time(8, 0), work_end=time(9, 0))
        visit = make_visit("tarde", DEPOT_LAT + 0.5, DEPOT_LON, service_time_minutes=10, visit_id=1)

        result = optimize_route(vehicle, [visit])

        assert result.stops == []


class TestOptimizeRouteMetrics:
    def test_total_distance_is_sum_of_legs(self):
        vehicle = make_vehicle(capacity_kg=2, capacity_l=2)
        v1 = make_visit("v1", DEPOT_LAT + 0.01, DEPOT_LON, visit_id=1)
        v2 = make_visit("v2", DEPOT_LAT + 0.02, DEPOT_LON, visit_id=2)

        result = optimize_route(vehicle, [v2, v1])

        expected = (
            haversine_km(DEPOT_LAT, DEPOT_LON, v1.latitude, v1.longitude)
            + haversine_km(v1.latitude, v1.longitude, v2.latitude, v2.longitude)
        )
        assert result.total_distance_km == pytest.approx(expected, rel=1e-6)

    def test_total_duration_includes_travel_and_service_time(self):
        vehicle = make_vehicle(capacity_kg=2, capacity_l=2, speed=60.0)
        v1 = make_visit("v1", DEPOT_LAT + 0.01, DEPOT_LON, service_time_minutes=10, visit_id=1)
        v2 = make_visit("v2", DEPOT_LAT + 0.02, DEPOT_LON, service_time_minutes=20, visit_id=2)

        result = optimize_route(vehicle, [v2, v1])

        distance_km = (
            haversine_km(DEPOT_LAT, DEPOT_LON, v1.latitude, v1.longitude)
            + haversine_km(v1.latitude, v1.longitude, v2.latitude, v2.longitude)
        )
        expected_minutes = distance_km / 60.0 * 60.0 + 10 + 20
        assert result.total_duration_minutes == pytest.approx(expected_minutes, rel=1e-6)

    def test_faster_vehicle_shortens_duration(self):
        visits = [make_visit(f"v{i}", DEPOT_LAT + 0.01 * i, DEPOT_LON, visit_id=i) for i in range(1, 4)]

        slow = optimize_route(make_vehicle(capacity_kg=3, capacity_l=3, speed=20.0), visits)
        fast = optimize_route(make_vehicle(capacity_kg=3, capacity_l=3, speed=80.0), visits)

        assert fast.total_duration_minutes < slow.total_duration_minutes
        assert slow.total_distance_km == pytest.approx(fast.total_distance_km)

    def test_track_route_start_and_end_minutes(self):
        vehicle = make_vehicle(work_start=time(8, 0), work_end=time(18, 0))
        visit = make_visit("v1", DEPOT_LAT + 0.01, DEPOT_LON, service_time_minutes=5, visit_id=1)

        result = optimize_route(vehicle, [visit])

        assert result.start_minutes == 8 * 60
        assert result.end_minutes > 8 * 60


class TestOptimizeAllAssignment:
    def test_assigns_visits_to_nearest_depot_respecting_capacity(self):
        depot_a = make_vehicle(vehicle_id=1, capacity_kg=3, capacity_l=3)
        depot_b = make_vehicle(vehicle_id=2, capacity_kg=3, capacity_l=3)
        depot_b.latitude = DEPOT_LAT + 0.3
        near_a = make_visit("cerca de A", DEPOT_LAT + 0.01, DEPOT_LON, visit_id=1)
        near_b = make_visit("cerca de B", DEPOT_LAT + 0.31, DEPOT_LON, visit_id=2)

        routes, unassigned = optimize_all([depot_a, depot_b], [near_a, near_b])

        by_vehicle = {r.vehicle_id: [s.visit.name for s in r.stops] for r in routes}
        assert by_vehicle[1] == ["cerca de A"]
        assert by_vehicle[2] == ["cerca de B"]
        assert unassigned == []

    def test_prioritizes_high_priority_when_capacity_insufficient(self):
        vehicle = make_vehicle(vehicle_id=1, capacity_kg=1, capacity_l=1)
        low = make_visit("baja", DEPOT_LAT + 0.01, DEPOT_LON, priority=1, visit_id=1)
        high = make_visit("alta", DEPOT_LAT + 0.02, DEPOT_LON, priority=5, visit_id=2)

        routes, unassigned = optimize_all([vehicle], [low, high])

        assert [s.visit.name for s in routes[0].stops] == ["alta"]
        assert [v.name for v in unassigned] == ["baja"]

    def test_balances_load_across_vehicles_at_same_depot(self):
        v1 = make_vehicle(vehicle_id=1, capacity_kg=2, capacity_l=2)
        v2 = make_vehicle(vehicle_id=2, capacity_kg=2, capacity_l=2)
        visits = [make_visit(f"v{i}", DEPOT_LAT + 0.01 * i, DEPOT_LON, visit_id=i) for i in range(1, 4)]

        routes, unassigned = optimize_all([v1, v2], visits)

        assert unassigned == []
        counts = {r.vehicle_id: len(r.stops) for r in routes}
        assert sum(counts.values()) == 3
        assert max(counts.values()) - min(counts.values()) <= 1

    def test_empty_vehicles_returns_no_routes_and_all_unassigned(self):
        visit = make_visit("única", DEPOT_LAT + 0.01, DEPOT_LON, visit_id=1)

        routes, unassigned = optimize_all([], [visit])

        assert routes == []
        assert [v.name for v in unassigned] == ["única"]

    def test_empty_visits_returns_no_routes(self):
        routes, unassigned = optimize_all([make_vehicle(vehicle_id=1)], [])

        assert routes == []
        assert unassigned == []

    def test_optimize_all_is_deterministic(self):
        vehicles = [make_vehicle(vehicle_id=i, capacity_kg=2, capacity_l=2) for i in (1, 2)]
        visits = [make_visit(f"v{j}", DEPOT_LAT + 0.01 * j, DEPOT_LON + 0.02 * j, visit_id=j) for j in range(1, 5)]

        result_a, _ = optimize_all(vehicles, visits)
        result_b, _ = optimize_all(vehicles, visits)

        shape_a = [(r.vehicle_id, [s.visit.id for s in r.stops]) for r in result_a]
        shape_b = [(r.vehicle_id, [s.visit.id for s in r.stops]) for r in result_b]
        assert shape_a == shape_b

    def test_orders_stops_nearest_neighbor_from_each_depot(self):
        vehicle = make_vehicle(vehicle_id=1, capacity_kg=3, capacity_l=3)
        cerca = make_visit("cerca", DEPOT_LAT + 0.0001, DEPOT_LON, visit_id=1)
        lejos = make_visit("lejos", DEPOT_LAT + 0.15, DEPOT_LON, visit_id=2)
        medio = make_visit("medio", DEPOT_LAT + 0.05, DEPOT_LON, visit_id=3)

        routes, _ = optimize_all([vehicle], [lejos, medio, cerca])

        assert [s.visit.name for s in routes[0].stops] == ["cerca", "medio", "lejos"]

    def test_time_window_visit_reported_unassigned_when_incompatible(self):
        vehicle = make_vehicle(vehicle_id=1, capacity_kg=100, capacity_l=100)
        visit = make_visit(
            "cerrada",
            DEPOT_LAT + 0.01,
            DEPOT_LON,
            time_window_start=time(0, 0),
            time_window_end=time(1, 0),
            visit_id=1,
        )

        routes, unassigned = optimize_all([vehicle], [visit])

        assert routes == []
        assert [v.name for v in unassigned] == ["cerrada"]
