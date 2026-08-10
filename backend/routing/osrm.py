import requests
from django.conf import settings


def enabled():
    return getattr(settings, "ROUTING_OSRM", False)


def _base_url():
    return getattr(settings, "ROUTING_OSRM_URL", "https://router.project-osrm.org")


def _timeout():
    return getattr(settings, "ROUTING_OSRM_TIMEOUT", 5.0)


def _coordinates_param(points):
    return ";".join(f"{lon},{lat}" for lat, lon in points)


def polyline5_decode(encoded):
    points = []
    index = 0
    lat = 0
    lon = 0
    length = len(encoded)
    while index < length:
        result = 0
        shift = 0
        while True:
            b = ord(encoded[index]) - 63
            index += 1
            result += (b & 0x1F) << shift
            shift += 5
            if b < 0x20:
                break
        lat += ~(result >> 1) if result & 1 else result >> 1
        result = 0
        shift = 0
        while True:
            b = ord(encoded[index]) - 63
            index += 1
            result += (b & 0x1F) << shift
            shift += 5
            if b < 0x20:
                break
        lon += ~(result >> 1) if result & 1 else result >> 1
        points.append((lat / 1e5, lon / 1e5))
    return points


def fetch_route_geometry(points):
    """Geometría [lat, lon] que sigue las calles para la secuencia dada, o None si no hay red."""
    if not enabled() or len(points) < 2:
        return None
    url = f"{_base_url()}/route/v1/driving/{_coordinates_param(points)}?overview=full&geometries=polyline"
    try:
        response = requests.get(url, timeout=_timeout())
        response.raise_for_status()
        data = response.json()
        if data.get("code") != "Ok" or not data.get("routes"):
            return None
        return [[lat, lon] for lat, lon in polyline5_decode(data["routes"][0]["geometry"])]
    except (requests.RequestException, OSError, ValueError, KeyError):
        return None


def fetch_distance_time_matrix(points):
    """Matrices de distancia (km) y tiempo (min) por calles entre todos los pares, o None si falla."""
    if not enabled() or len(points) < 2:
        return None
    url = f"{_base_url()}/table/v1/driving/{_coordinates_param(points)}?annotations=distance,duration"
    try:
        response = requests.get(url, timeout=_timeout())
        response.raise_for_status()
        data = response.json()
        if data.get("code") != "Ok":
            return None
        distances = [[value / 1000.0 for value in row] for row in data["distances"]]
        durations = [[value / 60.0 for value in row] for row in data["durations"]]
        return distances, durations
    except (requests.RequestException, OSError, ValueError, KeyError):
        return None
