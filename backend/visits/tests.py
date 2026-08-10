import pytest
from rest_framework import status
from rest_framework.test import APIClient

from visits.models import Visit

pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def visit_payload():
    return {
        "name": "Bodega Norte",
        "address": "Av. Amazonas y Naciones Unidas",
        "latitude": -0.180653,
        "longitude": -78.467838,
        "service_time_minutes": 10,
        "priority": 2,
        "weight_kg": 25.0,
        "volume_l": 40.0,
        "time_window_start": "09:00",
        "time_window_end": "12:00",
    }


def _url(detail_id=None):
    from django.urls import reverse

    if detail_id is None:
        return reverse("visit-list")
    return reverse("visit-detail", args=[detail_id])


class TestCreateVisit:
    @pytest.mark.smoke
    def test_create_visit_returns_201(self, client, visit_payload):
        response = client.post(_url(), visit_payload, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        body = response.json()
        assert body["name"] == "Bodega Norte"
        assert body["service_time_minutes"] == 10
        assert body["priority"] == 2
        assert body["weight_kg"] == 25.0
        assert body["volume_l"] == 40.0
        assert body["time_window_start"] == "09:00:00"
        assert body["time_window_end"] == "12:00:00"
        assert Visit.objects.count() == 1

    def test_create_visit_with_defaults(self, client, visit_payload):
        visit_payload.pop("service_time_minutes")
        visit_payload.pop("priority")
        visit_payload.pop("address")
        visit_payload.pop("weight_kg")
        visit_payload.pop("volume_l")
        visit_payload.pop("time_window_start")
        visit_payload.pop("time_window_end")
        response = client.post(_url(), visit_payload, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["service_time_minutes"] == 5
        assert response.json()["priority"] == 1
        assert response.json()["address"] == ""
        assert response.json()["weight_kg"] == 0.0
        assert response.json()["volume_l"] == 0.0
        assert response.json()["time_window_start"] is None
        assert response.json()["time_window_end"] is None


class TestVisitValidation:
    def test_rejects_missing_name(self, client, visit_payload):
        visit_payload.pop("name")
        response = client.post(_url(), visit_payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_rejects_zero_service_time(self, client, visit_payload):
        visit_payload["service_time_minutes"] = 0
        response = client.post(_url(), visit_payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_rejects_longitude_out_of_range(self, client, visit_payload):
        visit_payload["longitude"] = -190.0
        response = client.post(_url(), visit_payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST


class TestReadVisits:
    def test_list_visits(self, client, visit_payload):
        Visit.objects.create(**visit_payload)
        response = client.get(_url())

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["count"] == 1
        assert response.json()["results"][0]["name"] == "Bodega Norte"

    def test_list_visits_uses_page_size_ten(self, client, visit_payload):
        for i in range(12):
            Visit.objects.create(**dict(visit_payload, name=f"Bodega {i:02d}"))
        response = client.get(_url())

        body = response.json()
        assert body["count"] == 12
        assert len(body["results"]) == 10


class TestSearchVisits:
    def test_search_filters_by_name(self, client, visit_payload):
        Visit.objects.create(**visit_payload)
        other = dict(visit_payload, name="Sucursal Centro")
        Visit.objects.create(**other)

        response = client.get(_url(), {"search": "Sucursal"})

        assert response.status_code == status.HTTP_200_OK
        names = [item["name"] for item in response.json()["results"]]
        assert names == ["Sucursal Centro"]


class TestUpdateVisit:
    def test_full_update(self, client, visit_payload):
        visit = Visit.objects.create(**visit_payload)
        visit_payload["name"] = "Bodega Sur"
        response = client.put(_url(visit.id), visit_payload, format="json")

        assert response.status_code == status.HTTP_200_OK
        visit.refresh_from_db()
        assert visit.name == "Bodega Sur"


class TestDeleteVisit:
    @pytest.mark.smoke
    def test_delete_visit(self, client, visit_payload):
        visit = Visit.objects.create(**visit_payload)
        response = client.delete(_url(visit.id))

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert Visit.objects.count() == 0
