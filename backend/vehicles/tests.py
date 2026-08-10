import pytest
from rest_framework import status
from rest_framework.test import APIClient

from vehicles.models import Vehicle

pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def vehicle_payload():
    return {
        "name": "Repartidor 01",
        "capacity_kg": 1000.0,
        "capacity_l": 800.0,
        "average_speed_kmh": 40.0,
        "latitude": -0.180653,
        "longitude": -78.467838,
        "work_start": "08:00",
        "work_end": "18:00",
        "lunch_start": "13:00",
        "lunch_end": "14:00",
    }


def _url(detail_id=None):
    from django.urls import reverse

    if detail_id is None:
        return reverse("vehicle-list")
    return reverse("vehicle-detail", args=[detail_id])


class TestCreateVehicle:
    @pytest.mark.smoke
    def test_create_vehicle_returns_201_with_fields(self, client, vehicle_payload):
        response = client.post(_url(), vehicle_payload, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        body = response.json()
        assert body["name"] == vehicle_payload["name"]
        assert body["capacity_kg"] == 1000.0
        assert body["capacity_l"] == 800.0
        assert body["average_speed_kmh"] == 40.0
        assert body["latitude"] == pytest.approx(-0.180653)
        assert body["longitude"] == pytest.approx(-78.467838)
        assert body["work_start"] == "08:00:00"
        assert body["lunch_end"] == "14:00:00"
        assert "id" in body
        assert Vehicle.objects.count() == 1

    def test_create_vehicle_with_default_speed(self, client, vehicle_payload):
        vehicle_payload.pop("average_speed_kmh")
        response = client.post(_url(), vehicle_payload, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["average_speed_kmh"] == 40.0


class TestVehicleValidation:
    def test_rejects_negative_capacity_kg(self, client, vehicle_payload):
        vehicle_payload["capacity_kg"] = -1
        response = client.post(_url(), vehicle_payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_rejects_missing_name(self, client, vehicle_payload):
        vehicle_payload.pop("name")
        response = client.post(_url(), vehicle_payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_rejects_latitude_out_of_range(self, client, vehicle_payload):
        vehicle_payload["latitude"] = 95.0
        response = client.post(_url(), vehicle_payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_rejects_non_positive_speed(self, client, vehicle_payload):
        vehicle_payload["average_speed_kmh"] = -5
        response = client.post(_url(), vehicle_payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST


class TestReadVehicles:
    def test_list_vehicles(self, client, vehicle_payload):
        Vehicle.objects.create(**vehicle_payload)
        response = client.get(_url())

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["count"] == 1
        assert response.json()["results"][0]["name"] == "Repartidor 01"

    def test_retrieve_vehicle(self, client, vehicle_payload):
        vehicle = Vehicle.objects.create(**vehicle_payload)
        response = client.get(_url(vehicle.id))

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["id"] == vehicle.id


class TestSearchVehicles:
    def test_search_filters_by_name(self, client, vehicle_payload):
        Vehicle.objects.create(**vehicle_payload)
        other = dict(vehicle_payload, name="Furgoneta 02")
        Vehicle.objects.create(**other)

        response = client.get(_url(), {"search": "Furgoneta"})

        assert response.status_code == status.HTTP_200_OK
        names = [item["name"] for item in response.json()["results"]]
        assert names == ["Furgoneta 02"]


class TestPaginationVehicles:
    def test_list_vehicles_uses_page_size_ten(self, client, vehicle_payload):
        for i in range(12):
            Vehicle.objects.create(**dict(vehicle_payload, name=f"Repartidor {i:02d}"))
        response = client.get(_url())

        body = response.json()
        assert body["count"] == 12
        assert len(body["results"]) == 10


class TestUpdateVehicle:
    def test_partial_update(self, client, vehicle_payload):
        vehicle = Vehicle.objects.create(**vehicle_payload)
        response = client.patch(_url(vehicle.id), {"capacity_kg": 1200}, format="json")

        assert response.status_code == status.HTTP_200_OK
        vehicle.refresh_from_db()
        assert vehicle.capacity_kg == 1200


class TestDeleteVehicle:
    @pytest.mark.smoke
    def test_delete_vehicle(self, client, vehicle_payload):
        vehicle = Vehicle.objects.create(**vehicle_payload)
        response = client.delete(_url(vehicle.id))

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert Vehicle.objects.count() == 0
