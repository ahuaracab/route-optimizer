import datetime

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from routing.models import Optimization, RouteStop
from vehicles.models import Vehicle
from visits.models import Visit

pytestmark = pytest.mark.django_db

DEPOT_LAT, DEPOT_LON = -0.180653, -78.467838


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def vehicle():
    return Vehicle.objects.create(
        name="Camión 1",
        capacity_kg=3,
        capacity_l=3,
        average_speed_kmh=40.0,
        latitude=DEPOT_LAT,
        longitude=DEPOT_LON,
    )


@pytest.fixture
def visits():
    return [
        Visit.objects.create(
            name="Norte",
            latitude=DEPOT_LAT + 0.001,
            longitude=DEPOT_LON,
            priority=1,
            weight_kg=1,
            volume_l=1,
        ),
        Visit.objects.create(
            name="Centro",
            latitude=DEPOT_LAT + 0.01,
            longitude=DEPOT_LON + 0.005,
            priority=2,
            weight_kg=1,
            volume_l=1,
        ),
        Visit.objects.create(
            name="Sur",
            latitude=DEPOT_LAT - 0.02,
            longitude=DEPOT_LON,
            priority=3,
            weight_kg=1,
            volume_l=1,
        ),
    ]


def _url(action=None, pk=None, stop_id=None):
    from django.urls import reverse

    if pk is None:
        name = "optimization-list" if action is None else f"optimization-{action}"
        return reverse(name)
    if action in ("deliver-stop", "fail-stop"):
        return reverse(f"optimization-{action}", kwargs={"pk": pk, "stop_id": stop_id})
    return reverse(f"optimization-{action}", args=[pk])


class TestCreateOptimization:
    @pytest.mark.smoke
    def test_create_optimization_persists_routes_and_stops(self, client, vehicle, visits):
        today = datetime.date.today()
        response = client.post(
            _url(),
            {
                "date": today.isoformat(),
                "vehicle_ids": [vehicle.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED
        body = response.json()
        assert body["status"] == Optimization.Status.PENDING
        assert len(body["routes"]) == 1
        route = body["routes"][0]
        assert route["vehicle_id"] == vehicle.id
        assert [stop["visit"]["name"] for stop in route["stops"]] == ["Norte", "Centro", "Sur"]
        assert route["start_minutes"] >= 0
        assert route["end_minutes"] > route["start_minutes"]
        assert route["geometry"] is None
        assert Optimization.objects.count() == 1
        assert RouteStop.objects.count() == 3

    def test_create_returns_400_when_vehicle_does_not_exist(self, client, visits):
        response = client.post(
            _url(),
            {
                "date": datetime.date.today().isoformat(),
                "vehicle_ids": [9999],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_returns_400_when_visit_does_not_exist(self, client, vehicle):
        response = client.post(
            _url(),
            {
                "date": datetime.date.today().isoformat(),
                "vehicle_ids": [vehicle.id],
                "visit_ids": [9999],
            },
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_returns_400_when_vehicle_busy_same_day(self, client, vehicle, visits):
        today = datetime.date.today()
        response = client.post(
            _url(),
            {
                "date": today.isoformat(),
                "vehicle_ids": [vehicle.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED

        response = client.post(
            _url(),
            {
                "date": today.isoformat(),
                "vehicle_ids": [vehicle.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "ocupado" in response.json()["detail"]

    def test_create_returns_400_when_visit_already_planned_same_day(self, client, vehicle, visits):
        today = datetime.date.today()
        other = Vehicle.objects.create(
            name="Camión 2",
            capacity_kg=3,
            capacity_l=3,
            average_speed_kmh=40.0,
            latitude=DEPOT_LAT,
            longitude=DEPOT_LON,
        )
        response = client.post(
            _url(),
            {
                "date": today.isoformat(),
                "vehicle_ids": [vehicle.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED

        response = client.post(
            _url(),
            {
                "date": today.isoformat(),
                "vehicle_ids": [other.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "no disponibles" in response.json()["detail"]

    def test_create_reports_unassigned_when_capacity_insufficient(self, client, visits):
        small = Vehicle.objects.create(
            name="Camión chico",
            capacity_kg=1,
            capacity_l=1,
            average_speed_kmh=40.0,
            latitude=DEPOT_LAT,
            longitude=DEPOT_LON,
        )
        response = client.post(
            _url(),
            {
                "date": datetime.date.today().isoformat(),
                "vehicle_ids": [small.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED
        body = response.json()
        assert len(body["routes"]) == 1
        assert len(body["routes"][0]["stops"]) == 1
        assert len(body["unassigned_visits"]) == 2


class TestOptimizationLifecycle:
    @pytest.mark.smoke
    def test_confirm_then_complete(self, client, vehicle, visits):
        response = client.post(
            _url(),
            {
                "date": datetime.date.today().isoformat(),
                "vehicle_ids": [vehicle.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )
        optimization_id = response.json()["id"]

        response = client.post(_url("confirm", optimization_id))
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["status"] == Optimization.Status.CONFIRMED
        assert response.json()["confirmed_at"] is not None

        response = client.post(_url("complete", optimization_id))
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["status"] == Optimization.Status.COMPLETED

    def test_confirm_twice_returns_400(self, client, vehicle, visits):
        response = client.post(
            _url(),
            {
                "date": datetime.date.today().isoformat(),
                "vehicle_ids": [vehicle.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )
        optimization_id = response.json()["id"]

        client.post(_url("confirm", optimization_id))
        response = client.post(_url("confirm", optimization_id))

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_cancel_frees_vehicle(self, client, vehicle, visits):
        today = datetime.date.today()
        response = client.post(
            _url(),
            {
                "date": today.isoformat(),
                "vehicle_ids": [vehicle.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )
        optimization_id = response.json()["id"]

        response = client.post(_url("cancel", optimization_id))
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["status"] == Optimization.Status.CANCELLED

        response = client.post(
            _url(),
            {
                "date": today.isoformat(),
                "vehicle_ids": [vehicle.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED


class TestResolveStops:
    @pytest.mark.smoke
    def test_deliver_and_fail_stops(self, client, vehicle, visits):
        response = client.post(
            _url(),
            {
                "date": datetime.date.today().isoformat(),
                "vehicle_ids": [vehicle.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )
        body = response.json()
        optimization_id = body["id"]
        client.post(_url("confirm", optimization_id))

        route = body["routes"][0]
        first, second = route["stops"][0], route["stops"][1]

        response = client.post(_url("deliver-stop", optimization_id, first["id"]))
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["routes"][0]["stops"][0]["status"] == RouteStop.Status.DELIVERED

        response = client.post(_url("fail-stop", optimization_id, second["id"]))
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["routes"][0]["stops"][1]["status"] == RouteStop.Status.FAILED

    def test_resolve_requires_confirmed(self, client, vehicle, visits):
        response = client.post(
            _url(),
            {
                "date": datetime.date.today().isoformat(),
                "vehicle_ids": [vehicle.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )
        body = response.json()
        optimization_id = body["id"]
        stop_id = body["routes"][0]["stops"][0]["id"]

        response = client.post(_url("deliver-stop", optimization_id, stop_id), {"stop_id": stop_id})

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_delivered_visit_cannot_be_replanned(self, client, vehicle, visits):
        today = datetime.date.today()
        response = client.post(
            _url(),
            {
                "date": today.isoformat(),
                "vehicle_ids": [vehicle.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )
        body = response.json()
        optimization_id = body["id"]
        stop_id = body["routes"][0]["stops"][0]["id"]
        client.post(_url("confirm", optimization_id))
        client.post(_url("deliver-stop", optimization_id, stop_id), {"stop_id": stop_id})

        delivered_visit_id = body["routes"][0]["stops"][0]["visit"]["id"]
        other = Vehicle.objects.create(
            name="Camión 2",
            capacity_kg=3,
            capacity_l=3,
            average_speed_kmh=40.0,
            latitude=DEPOT_LAT,
            longitude=DEPOT_LON,
        )
        response = client.post(
            _url(),
            {
                "date": today.isoformat(),
                "vehicle_ids": [other.id],
                "visit_ids": [delivered_visit_id],
            },
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "no disponibles" in response.json()["detail"]


class TestAvailableResources:
    def _url_available(self):
        from django.urls import reverse

        return reverse("available-resources")

    def test_available_returns_all_when_nothing_planned(self, client, vehicle, visits):
        today = datetime.date.today()
        response = client.get(self._url_available(), {"date": today.isoformat()})

        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert {v["name"] for v in body["vehicles"]} == {"Camión 1"}
        assert {v["name"] for v in body["visits"]} == {"Norte", "Centro", "Sur"}

    def test_available_excludes_busy_vehicle_and_planned_visit(self, client, vehicle, visits):
        today = datetime.date.today()
        client.post(
            _url(),
            {
                "date": today.isoformat(),
                "vehicle_ids": [vehicle.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )

        response = client.get(self._url_available(), {"date": today.isoformat()})

        body = response.json()
        assert body["vehicles"] == []
        assert body["visits"] == []

    def test_available_requires_date(self, client):
        response = client.get(self._url_available())

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_available_rejects_bad_date(self, client):
        response = client.get(self._url_available(), {"date": "not-a-date"})

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_failed_visit_available_next_day(self, client, vehicle, visits):
        today = datetime.date.today()
        tomorrow = today + datetime.timedelta(days=1)
        response = client.post(
            _url(),
            {
                "date": today.isoformat(),
                "vehicle_ids": [vehicle.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )
        body = response.json()
        optimization_id = body["id"]
        client.post(_url("confirm", optimization_id))
        for stop in body["routes"][0]["stops"]:
            client.post(_url("fail-stop", optimization_id, stop["id"]))

        response = client.get(self._url_available(), {"date": tomorrow.isoformat()})

        body = response.json()
        assert {v["name"] for v in body["vehicles"]} == {"Camión 1"}
        assert {v["name"] for v in body["visits"]} == {"Norte", "Centro", "Sur"}

    def test_failed_visit_still_unavailable_same_day(self, client, vehicle, visits):
        today = datetime.date.today()
        response = client.post(
            _url(),
            {
                "date": today.isoformat(),
                "vehicle_ids": [vehicle.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )
        body = response.json()
        optimization_id = body["id"]
        client.post(_url("confirm", optimization_id))
        for stop in body["routes"][0]["stops"]:
            client.post(_url("fail-stop", optimization_id, stop["id"]))

        other = Vehicle.objects.create(
            name="Camión 2",
            capacity_kg=3,
            capacity_l=3,
            average_speed_kmh=40.0,
            latitude=DEPOT_LAT,
            longitude=DEPOT_LON,
        )
        response = client.post(
            _url(),
            {
                "date": today.isoformat(),
                "vehicle_ids": [other.id],
                "visit_ids": [v.id for v in visits],
            },
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "no disponibles" in response.json()["detail"]
