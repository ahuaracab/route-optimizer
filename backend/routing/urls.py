from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AvailableViewSet, OptimizationViewSet

router = DefaultRouter()
router.register("optimizations", OptimizationViewSet, basename="optimization")
router.register("available", AvailableViewSet, basename="available")

urlpatterns = [
    path("", include(router.urls)),
]
