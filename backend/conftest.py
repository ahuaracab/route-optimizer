import pytest


@pytest.fixture(autouse=True)
def disable_osrm(settings):
    settings.ROUTING_OSRM = False
