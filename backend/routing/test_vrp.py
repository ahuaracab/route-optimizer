import datetime

import pytest
from django.test import override_settings

from routing import osrm, services, vrp
from vehicles.models import Vehicle
from visits.models import Visit

pytestmark = pytest.mark.django_db

DEPOT_LAT, DEPOT_LON = -0.180653, -78.467838


def make_vehicle(vehicle_id, capacity_kg=100.0, capacity_l=100.0, speed=40.0, lat=DEPOT_LAT, lon=DEPOT_LON):
    return Vehicle(
        id=vehicle_id,
        name=f"Vehículo {vehicle_id}",
        capacity_kg=capacity_kg,
        capacity_l=capacity_l,
        average_speed_kmh=speed,
        latitude=lat,
        longitude=lon,
        work_start=datetime.time(8, 0),
        work_end=datetime.time(18, 0),
        lunch_start=datetime.time(13, 0),
        lunch_end=datetime.time(14, 0),
    )


def make_visit(
    visit_id,
    name,
    lat,
    lon,
    priority=1,
    weight_kg=1.0,
    volume_l=1.0,
    service_time_minutes=5,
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


def haversine_matrix(vehicles, visits):
    points = [(v.latitude, v.longitude) for v in vehicles]
    points += [(v.latitude, v.longitude) for v in visits]
    size = len(points)
    dist = [[0.0] * size for _ in range(size)]
    for i in range(size):
        for j in range(size):
            dist[i][j] = services.haversine_km(*points[i], *points[j])
    time = [[d / 40.0 * 60.0 for d in row] for row in dist]
    return dist, time


class TestVrpSolver:
    def test_prioritizes_high_priority_when_capacity_binds(self):
        vehicle = make_vehicle(1, capacity_kg=1, capacity_l=1)
        low = make_visit(1, "baja", DEPOT_LAT + 0.01, DEPOT_LON, priority=1)
        high = make_visit(2, "alta", DEPOT_LAT + 0.02, DEPOT_LON, priority=5)
        dist, time = haversine_matrix([vehicle], [low, high])

        routes, unassigned = vrp.solve([vehicle], [low, high], dist, time)

        assert [s.visit.name for s in routes[0].stops] == ["alta"]
        assert [v.name for v in unassigned] == ["baja"]

    def test_respects_dual_capacity(self):
        vehicle = make_vehicle(1, capacity_kg=2, capacity_l=10)
        visits = [
            make_visit(1, "pesada A", DEPOT_LAT + 0.01, DEPOT_LON, weight_kg=2, volume_l=1),
            make_visit(2, "pesada B", DEPOT_LAT + 0.02, DEPOT_LON, weight_kg=2, volume_l=1),
        ]
        dist, time = haversine_matrix([vehicle], visits)

        routes, unassigned = vrp.solve([vehicle], visits, dist, time)

        assert len(routes) == 1
        assert sum(s.visit.weight_kg for s in routes[0].stops) <= 2.0 + 1e-9
        assert len(unassigned) == 1

    def test_reports_time_window_visit_unassigned_when_incompatible(self):
        vehicle = make_vehicle(1, capacity_kg=100, capacity_l=100)
        visit = make_visit(
            1,
            "cerrada",
            DEPOT_LAT + 0.01,
            DEPOT_LON,
            time_window_start=datetime.time(0, 0),
            time_window_end=datetime.time(1, 0),
        )
        dist, time = haversine_matrix([vehicle], [visit])

        routes, unassigned = vrp.solve([vehicle], [visit], dist, time)

        assert routes == []
        assert [v.name for v in unassigned] == ["cerrada"]

    def test_assigns_visits_to_nearest_depot(self):
        depot_a = make_vehicle(1, capacity_kg=3, capacity_l=3)
        depot_b = make_vehicle(2, capacity_kg=3, capacity_l=3, lat=DEPOT_LAT + 0.3)
        near_a = make_visit(1, "cerca de A", DEPOT_LAT + 0.01, DEPOT_LON)
        near_b = make_visit(2, "cerca de B", DEPOT_LAT + 0.31, DEPOT_LON)
        dist, time = haversine_matrix([depot_a, depot_b], [near_a, near_b])

        routes, unassigned = vrp.solve([depot_a, depot_b], [near_a, near_b], dist, time)

        by_vehicle = {r.vehicle_id: [s.visit.name for s in r.stops] for r in routes}
        assert by_vehicle[1] == ["cerca de A"]
        assert by_vehicle[2] == ["cerca de B"]
        assert unassigned == []

    def test_is_deterministic(self):
        vehicles = [make_vehicle(1, capacity_kg=3, capacity_l=3), make_vehicle(2, capacity_kg=3, capacity_l=3)]
        visits = [
            make_visit(i, f"v{i}", DEPOT_LAT + 0.01 * i, DEPOT_LON + 0.02 * i, priority=(i % 3) + 1)
            for i in range(1, 5)
        ]
        dist, time = haversine_matrix(vehicles, visits)

        first, _ = vrp.solve(vehicles, visits, dist, time)
        second, _ = vrp.solve(vehicles, visits, dist, time)

        shape_a = [(r.vehicle_id, [s.visit.id for s in r.stops]) for r in first]
        shape_b = [(r.vehicle_id, [s.visit.id for s in r.stops]) for r in second]
        assert shape_a == shape_b

    def test_orders_by_shortest_distance_for_single_vehicle(self):
        vehicle = make_vehicle(1, capacity_kg=10, capacity_l=10)
        visits = [
            make_visit(1, "lejos", DEPOT_LAT + 0.15, DEPOT_LON),
            make_visit(2, "cerca", DEPOT_LAT + 0.0001, DEPOT_LON),
            make_visit(3, "medio", DEPOT_LAT + 0.05, DEPOT_LON),
        ]
        dist, time = haversine_matrix([vehicle], visits)

        routes, unassigned = vrp.solve([vehicle], visits, dist, time)

        assert [s.visit.name for s in routes[0].stops] == ["cerca", "medio", "lejos"]
        assert unassigned == []


class TestOptimizeAllWithOsrm:
    def test_optimize_all_uses_vrp_and_attaches_geometry(self, monkeypatch):
        vehicle = Vehicle.objects.create(
            name="Camión 1",
            capacity_kg=3,
            capacity_l=3,
            average_speed_kmh=40.0,
            latitude=DEPOT_LAT,
            longitude=DEPOT_LON,
        )
        visits = [
            Visit.objects.create(name="Alta", latitude=DEPOT_LAT + 0.01, longitude=DEPOT_LON, priority=5, weight_kg=2, volume_l=2),
            Visit.objects.create(name="Baja", latitude=DEPOT_LAT + 0.02, longitude=DEPOT_LON, priority=1, weight_kg=2, volume_l=2),
        ]
        monkeypatch.setattr(osrm, "fetch_distance_time_matrix", lambda points: haversine_matrix([vehicle], visits))
        monkeypatch.setattr(osrm, "fetch_route_geometry", lambda points: [[lat, lon] for lat, lon in points])

        with override_settings(ROUTING_OSRM=True):
            routes, unassigned = services.optimize_all([vehicle], visits)

        assert len(routes) == 1
        assert [s.visit.name for s in routes[0].stops] == ["Alta"]
        assert [v.name for v in unassigned] == ["Baja"]
        assert routes[0].geometry
        assert routes[0].geometry[0] == [vehicle.latitude, vehicle.longitude]

    def test_persist_optimization_stores_geometry(self, monkeypatch):
        vehicle = Vehicle.objects.create(
            name="Camión 1",
            capacity_kg=3,
            capacity_l=3,
            average_speed_kmh=40.0,
            latitude=DEPOT_LAT,
            longitude=DEPOT_LON,
        )
        visits = [Visit.objects.create(name="Única", latitude=DEPOT_LAT + 0.01, longitude=DEPOT_LON, priority=1, weight_kg=1, volume_l=1)]
        monkeypatch.setattr(osrm, "fetch_distance_time_matrix", lambda points: haversine_matrix([vehicle], visits))
        monkeypatch.setattr(osrm, "fetch_route_geometry", lambda points: [[lat, lon] for lat, lon in points])

        with override_settings(ROUTING_OSRM=True):
            routes, _ = services.optimize_all([vehicle], visits)
        optimization = services.persist_optimization(
            datetime.date.today(), {vehicle.id: vehicle}, routes
        )

        route_obj = optimization.routes.get()
        assert route_obj.geometry
        assert route_obj.geometry[0] == [vehicle.latitude, vehicle.longitude]

    def test_optimize_all_falls_back_to_heuristic_on_solver_failure(self, monkeypatch):
        vehicle = Vehicle.objects.create(
            name="Camión 1",
            capacity_kg=3,
            capacity_l=3,
            average_speed_kmh=40.0,
            latitude=DEPOT_LAT,
            longitude=DEPOT_LON,
        )
        visit = Visit.objects.create(name="Única", latitude=DEPOT_LAT + 0.01, longitude=DEPOT_LON, priority=1, weight_kg=1, volume_l=1)

        def boom(*args, **kwargs):
            raise RuntimeError("solver roto")

        monkeypatch.setattr(vrp, "solve", boom)
        with override_settings(ROUTING_OSRM=True):
            routes, unassigned = services.optimize_all([vehicle], [visit])

        assert len(routes) == 1
        assert [s.visit.name for s in routes[0].stops] == ["Única"]
        assert unassigned == []


class TestOsrmClient:
    def test_polyline5_decode_known_example(self):
        encoded = "_p~iF~ps|U_ulLnnqC_mqNvxq`@"

        points = osrm.polyline5_decode(encoded)

        assert len(points) == 3
        assert points[0] == pytest.approx((38.5, -120.2))
        assert points[1] == pytest.approx((40.7, -120.95))
        assert points[2] == pytest.approx((43.252, -126.453))

    def test_fetch_distance_time_matrix_parses_response(self, monkeypatch):
        class FakeResponse:
            def raise_for_status(self):
                pass

            def json(self):
                return {
                    "code": "Ok",
                    "distances": [[1000.0, 2000.0], [2000.0, 1000.0]],
                    "durations": [[60.0, 120.0], [120.0, 60.0]],
                }

        monkeypatch.setattr(osrm.requests, "get", lambda url, timeout: FakeResponse())
        with override_settings(ROUTING_OSRM=True):
            result = osrm.fetch_distance_time_matrix([(0.0, 0.0), (0.001, 0.001)])

        assert result == ([[1.0, 2.0], [2.0, 1.0]], [[1.0, 2.0], [2.0, 1.0]])

    def test_fetch_route_geometry_decodes_geometry(self, monkeypatch):
        class FakeResponse:
            def raise_for_status(self):
                pass

            def json(self):
                return {"code": "Ok", "routes": [{"geometry": "_p~iF~ps|U_ulLnnqC_mqNvxq`@"}]}

        monkeypatch.setattr(osrm.requests, "get", lambda url, timeout: FakeResponse())
        with override_settings(ROUTING_OSRM=True):
            result = osrm.fetch_route_geometry([(38.5, -120.2), (40.7, -120.95)])

        assert [p[0] for p in result] == pytest.approx([38.5, 40.7, 43.252])
        assert [p[1] for p in result] == pytest.approx([-120.2, -120.95, -126.453])

    def test_fetch_returns_none_when_network_fails(self, monkeypatch):
        def boom(url, timeout):
            raise OSError("sin red")

        monkeypatch.setattr(osrm.requests, "get", boom)
        with override_settings(ROUTING_OSRM=True):
            assert osrm.fetch_distance_time_matrix([(0.0, 0.0), (1.0, 1.0)]) is None
            assert osrm.fetch_route_geometry([(0.0, 0.0), (1.0, 1.0)]) is None

    def test_fetch_returns_none_when_disabled(self):
        with override_settings(ROUTING_OSRM=False):
            assert osrm.fetch_distance_time_matrix([(0.0, 0.0), (1.0, 1.0)]) is None
            assert osrm.fetch_route_geometry([(0.0, 0.0), (1.0, 1.0)]) is None
