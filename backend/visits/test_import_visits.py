import io

import openpyxl
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APIClient

from visits.models import Visit

pytestmark = pytest.mark.django_db

HEADERS = ["name", "address", "latitude", "longitude", "service_time_minutes", "priority"]


@pytest.fixture
def client():
    return APIClient()


def build_xlsx(rows, filename="visits.xlsx"):
    """Genera un archivo .xlsx subible con la fila de encabezados + filas."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(HEADERS)
    for row in rows:
        ws.append(row)
    buffer = io.BytesIO()
    wb.save(buffer)
    return SimpleUploadedFile(
        filename,
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


def _url():
    from django.urls import reverse

    return reverse("visit-import-visits")


class TestImportVisits:
    @pytest.mark.smoke
    def test_import_creates_visits_from_valid_xlsx(self, client):
        rows = [
            ["Bodega Norte", "Av. Amazonas", -0.180653, -78.467838, 10, 2],
            ["Bodega Sur", "Av. 10 de Agosto", -0.210706, -78.490543, 5, 1],
        ]
        response = client.post(_url(), {"file": build_xlsx(rows)}, format="multipart")

        assert response.status_code == status.HTTP_200_OK
        assert Visit.objects.count() == 2

    def test_import_returns_summary(self, client):
        rows = [["Bodega Norte", "Av. Amazonas", -0.180653, -78.467838, 10, 2]]
        response = client.post(_url(), {"file": build_xlsx(rows)}, format="multipart")

        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["created"] == 1
        assert body["errors"] == []

    def test_import_reports_invalid_rows_but_keeps_valid_ones(self, client):
        rows = [
            ["Bodega OK", "Av. Amazonas", -0.180653, -78.467838, 10, 2],
            ["Bodega Mala", "Av. Mal", 999, -78.467838, 5, 1],
        ]
        response = client.post(_url(), {"file": build_xlsx(rows)}, format="multipart")

        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["created"] == 1
        assert len(body["errors"]) == 1
        assert "Bodega Mala" in body["errors"][0]["name"]
        assert Visit.objects.count() == 1

    def test_import_defaults_service_time_and_priority(self, client):
        rows = [
            ["Bodega Sin Tiempo", "Av. Amazonas", -0.180653, -78.467838, None, None],
        ]
        response = client.post(_url(), {"file": build_xlsx(rows)}, format="multipart")

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["created"] == 1
        visit = Visit.objects.get()
        assert visit.service_time_minutes == 5
        assert visit.priority == 1

    def test_import_rejects_request_without_file(self, client):
        response = client.post(_url(), {}, format="multipart")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_import_rejects_invalid_file_extension(self, client):
        response = client.post(
            _url(),
            {"file": SimpleUploadedFile("data.csv", b"not excel", content_type="text/csv")},
            format="multipart",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_import_rejects_corrupt_xlsx(self, client):
        response = client.post(
            _url(),
            {"file": SimpleUploadedFile("visits.xlsx", b"not excel")},
            format="multipart",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_import_rejects_missing_required_column(self, client):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["name", "address"])
        ws.append(["Bodega X", "Av. Amazonas"])
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        response = client.post(
            _url(),
            {"file": SimpleUploadedFile("visits.xlsx", buffer.getvalue())},
            format="multipart",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_import_rejects_empty_file(self, client):
        response = client.post(_url(), {"file": build_xlsx([])}, format="multipart")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert Visit.objects.count() == 0
