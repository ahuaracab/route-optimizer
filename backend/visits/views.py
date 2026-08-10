import io

from django.utils.deconstruct import deconstructible
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Visit
from .serializers import VisitSerializer
from .services import import_visits_from_workbook

ALLOWED_EXTENSIONS = {".xlsx", ".xlsm"}


@deconstructible
class _FileExtensionValidator:
    def __init__(self, allowed_extensions):
        self.allowed_extensions = allowed_extensions

    def __call__(self, file):
        name = getattr(file, "name", "") or ""
        if not name.lower().endswith(tuple(self.allowed_extensions)):
            raise ValueError("El archivo debe ser un .xlsx")


class VisitViewSet(viewsets.ModelViewSet):
    queryset = Visit.objects.all()
    serializer_class = VisitSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["name"]

    @action(detail=False, methods=["post"], url_path="import")
    def import_visits(self, request):
        uploaded = request.FILES.get("file")
        if uploaded is None:
            return Response({"detail": "El parámetro 'file' es obligatorio."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            _FileExtensionValidator(ALLOWED_EXTENSIONS)(uploaded)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        try:
            import openpyxl

            workbook = openpyxl.load_workbook(io.BytesIO(uploaded.read()))
        except Exception:
            return Response(
                {"detail": "No se pudo leer el archivo como un Excel válido."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            result = import_visits_from_workbook(workbook)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        payload = {"created": result.created, "errors": result.errors}
        return Response(payload, status=status.HTTP_200_OK)
