import datetime
import math
from dataclasses import dataclass, field

from django.conf import settings

from .models import Optimization, OptimizationRoute, RouteStop
from vehicles.models import Vehicle
from visits.models import Visit


def haversine_km(lat1, lon1, lat2, lon2):
    """Distancia entre dos puntos en la esfera terrestre (km)."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def to_minutes(t):
    """Convierte un datetime.time (o "HH:MM") a minutos desde medianoche."""
    if isinstance(t, datetime.time):
        return t.hour * 60 + t.minute
    hour, minute = str(t).split(":")[:2]
    return int(hour) * 60 + int(minute)


@dataclass
class TimedStop:
    """Parada con horas planificadas de llegada y salida (min desde 00:00)."""

    visit: object
    arrival_minutes: int = 0
    departure_minutes: int = 0


@dataclass
class RouteResult:
    vehicle_id: int
    stops: list = field(default_factory=list)
    total_distance_km: float = 0.0
    total_duration_minutes: float = 0.0
    start_minutes: int = 0
    end_minutes: int = 0
    geometry: list = field(default_factory=list)


def _fits_capacity(vehicle, visits, candidate):
    """Un vehículo no puede exceder su capacidad en kg NI en litros."""
    used_kg = sum(v.weight_kg for v in visits) + candidate.weight_kg
    used_l = sum(v.volume_l for v in visits) + candidate.volume_l
    return used_kg <= vehicle.capacity_kg + 1e-9 and used_l <= vehicle.capacity_l + 1e-9


def _select_visits(vehicle, visits):
    """Elige visitas por prioridad desc dentro de la capacidad dual del vehículo."""
    prioritized = sorted(visits, key=lambda v: (-v.priority, v.id))
    selected = []
    for visit in prioritized:
        if _fits_capacity(vehicle, selected, visit):
            selected.append(visit)
    return selected


def _arrival_if_feasible(vehicle, clock, lat, lon, visit):
    """
    Calcula la hora de llegada factible a una visita o None.

    Reglas: se espera a la ventana de inicio; no se atiende durante el almuerzo
    (si el servicio caería en almuerzo, se traslada a su fin); no se atiende
    después del cierre de la ventana ni fuera de la jornada laboral.
    """
    travel_minutes = (
        haversine_km(lat, lon, visit.latitude, visit.longitude) / vehicle.average_speed_kmh * 60
    )
    arrival = clock + travel_minutes

    if visit.time_window_start is not None:
        window_start = to_minutes(visit.time_window_start)
        if arrival < window_start:
            arrival = window_start

    lunch_start = to_minutes(vehicle.lunch_start)
    lunch_end = to_minutes(vehicle.lunch_end)
    service = visit.service_time_minutes
    if arrival < lunch_end and arrival + service > lunch_start:
        arrival = lunch_end

    if visit.time_window_end is not None and arrival > to_minutes(visit.time_window_end):
        return None
    if arrival + service > to_minutes(vehicle.work_end):
        return None
    return arrival


def _order_nearest_neighbor_timed(vehicle, visits):
    """Ordena con vecino más cercano partiendo del depósito y respetando horarios."""
    remaining = list(visits)
    route = []
    clock = to_minutes(vehicle.work_start)
    lat, lon = vehicle.latitude, vehicle.longitude

    while remaining:
        best, best_arrival = None, None
        for candidate in sorted(
            remaining,
            key=lambda v: (haversine_km(lat, lon, v.latitude, v.longitude), v.id),
        ):
            arrival = _arrival_if_feasible(vehicle, clock, lat, lon, candidate)
            if arrival is not None:
                best, best_arrival = candidate, arrival
                break

        if best is None:
            break

        departure = best_arrival + best.service_time_minutes
        route.append(TimedStop(visit=best, arrival_minutes=best_arrival, departure_minutes=departure))
        lat, lon = best.latitude, best.longitude
        clock = departure
        remaining.remove(best)

    return route, remaining


def _compute_metrics(vehicle, stops):
    """Distancia recorrida y duración total (incluye esperas) de una ruta."""
    if not stops:
        return 0.0, 0.0, to_minutes(vehicle.work_start), to_minutes(vehicle.work_start)

    distance_km = 0.0
    lat, lon = vehicle.latitude, vehicle.longitude
    for stop in stops:
        distance_km += haversine_km(lat, lon, stop.visit.latitude, stop.visit.longitude)
        lat, lon = stop.visit.latitude, stop.visit.longitude

    start_minutes = to_minutes(vehicle.work_start)
    end_minutes = stops[-1].departure_minutes
    return distance_km, end_minutes - start_minutes, start_minutes, end_minutes


def optimize_route(vehicle, visits):
    """Heurística determinista de un solo vehículo respetando capacidad y horarios."""
    selected = _select_visits(vehicle, visits)
    stops, _ = _order_nearest_neighbor_timed(vehicle, selected)
    distance, duration, start, end = _compute_metrics(vehicle, stops)
    return RouteResult(
        vehicle_id=vehicle.id,
        stops=stops,
        total_distance_km=distance,
        total_duration_minutes=duration,
        start_minutes=start,
        end_minutes=end,
    )


def _remaining_fraction(vehicle, remaining_kg, remaining_l):
    kg_ratio = remaining_kg / vehicle.capacity_kg if vehicle.capacity_kg else 0.0
    l_ratio = remaining_l / vehicle.capacity_l if vehicle.capacity_l else 0.0
    return min(kg_ratio, l_ratio)


def _assign_visits(vehicles, visits):
    """Reparte visitas entre vehículos por prioridad, depósito más cercano y capacidad dual."""
    remaining_kg = {v.id: v.capacity_kg for v in vehicles}
    remaining_l = {v.id: v.capacity_l for v in vehicles}
    assignment = {v.id: [] for v in vehicles}

    for visit in sorted(visits, key=lambda v: (-v.priority, v.id)):
        available = [
            v
            for v in vehicles
            if remaining_kg[v.id] + 1e-9 >= visit.weight_kg and remaining_l[v.id] + 1e-9 >= visit.volume_l
        ]
        if not available:
            break
        best = min(
            available,
            key=lambda v: (
                haversine_km(visit.latitude, visit.longitude, v.latitude, v.longitude),
                -_remaining_fraction(v, remaining_kg[v.id], remaining_l[v.id]),
                v.id,
            ),
        )
        assignment[best.id].append(visit)
        remaining_kg[best.id] -= visit.weight_kg
        remaining_l[best.id] -= visit.volume_l

    return assignment


def optimize_all(vehicles, visits):
    """Optimiza la flota completa respetando capacidad dual y horarios.

    Con `ROUTING_OSRM` activo usa OR-Tools VRP sobre una matriz real de calles
    (OSRM) y dibuja la geometría por las pistas; si falla la red, cae a la
    heurística determinista. Devuelve (rutas, visitas_no_asignadas). Una visita
    no asignada puede deberse a falta de capacidad, a que ninguna ventana
    horaria es compatible o a que ningún vehículo puede atenderla en su jornada.
    """
    if not vehicles:
        return [], list(visits)

    if settings.ROUTING_OSRM:
        try:
            return _optimize_vrp(vehicles, visits)
        except Exception:
            pass

    return _optimize_heuristic(vehicles, visits)


def _optimize_heuristic(vehicles, visits):
    assignment = _assign_visits(vehicles, visits)
    routes = []
    for vehicle in sorted(vehicles, key=lambda v: v.id):
        stops, _ = _order_nearest_neighbor_timed(vehicle, assignment[vehicle.id])
        if stops:
            distance, duration, start, end = _compute_metrics(vehicle, stops)
            routes.append(
                RouteResult(
                    vehicle_id=vehicle.id,
                    stops=stops,
                    total_distance_km=distance,
                    total_duration_minutes=duration,
                    start_minutes=start,
                    end_minutes=end,
                )
            )

    assigned_ids = {stop.visit.id for route in routes for stop in route.stops}
    unassigned = [visit for visit in visits if visit.id not in assigned_ids]
    return routes, unassigned


def _optimize_vrp(vehicles, visits):
    from . import osrm, vrp

    points = [(v.latitude, v.longitude) for v in vehicles]
    points += [(v.latitude, v.longitude) for v in visits]

    matrix = None
    if len(points) <= settings.ROUTING_OSRM_MAX_NODES:
        matrix = osrm.fetch_distance_time_matrix(points)

    if matrix is not None:
        dist_km, time_min = matrix
    else:
        dist_km, time_min = _haversine_matrices(vehicles, visits)

    routes, unassigned = vrp.solve(vehicles, visits, dist_km, time_min)

    for route in routes:
        vehicle = next(v for v in vehicles if v.id == route.vehicle_id)
        geometry_points = [(vehicle.latitude, vehicle.longitude)]
        geometry_points += [(stop.visit.latitude, stop.visit.longitude) for stop in route.stops]
        route.geometry = osrm.fetch_route_geometry(geometry_points) or []
    return routes, unassigned


def _haversine_matrices(vehicles, visits):
    points = [(v.latitude, v.longitude) for v in vehicles]
    points += [(v.latitude, v.longitude) for v in visits]
    speeds = [v.average_speed_kmh or 40.0 for v in vehicles]
    nominal_speed = sum(speeds) / len(speeds) if speeds else 40.0

    size = len(points)
    dist_km = [[0.0] * size for _ in range(size)]
    time_min = [[0.0] * size for _ in range(size)]
    for i in range(size):
        for j in range(size):
            dist_km[i][j] = haversine_km(*points[i], *points[j])
            time_min[i][j] = dist_km[i][j] / nominal_speed * 60.0
    return dist_km, time_min


def busy_vehicle_ids(day):
    """Ids de vehículos con una ruta pendiente o confirmada para el día dado."""
    return set(
        OptimizationRoute.objects.filter(
            optimization__date=day,
            optimization__status__in=[
                Optimization.Status.PENDING,
                Optimization.Status.CONFIRMED,
            ],
        ).values_list("vehicle_id", flat=True)
    )


def available_vehicles(day):
    """Vehículos sin ruta activa (pendiente o confirmada) en el día dado."""
    return Vehicle.objects.exclude(id__in=busy_vehicle_ids(day))


def unavailable_visit_ids(day):
    """Ids de visitas que no se pueden planificar de nuevo para el día dado.

    Quedan excluidas las ya entregadas (nunca más), las que tienen una parada
    pendiente o confirmada el mismo día, y las que fallaron el mismo día
    (solo se pueden reintentar a partir del día siguiente).
    """
    delivered = RouteStop.objects.filter(
        status=RouteStop.Status.DELIVERED,
        route__optimization__status__in=[
            Optimization.Status.CONFIRMED,
            Optimization.Status.COMPLETED,
        ],
    ).values_list("visit_id", flat=True)

    planned_same_day = RouteStop.objects.filter(
        route__optimization__date=day,
        route__optimization__status__in=[
            Optimization.Status.PENDING,
            Optimization.Status.CONFIRMED,
        ],
    ).values_list("visit_id", flat=True)

    failed_same_day = RouteStop.objects.filter(
        status=RouteStop.Status.FAILED,
        route__optimization__date=day,
        route__optimization__status__in=[
            Optimization.Status.CONFIRMED,
            Optimization.Status.COMPLETED,
        ],
    ).values_list("visit_id", flat=True)

    return set(delivered) | set(planned_same_day) | set(failed_same_day)


def available_visits(day):
    """Visitas que se pueden incluir en una optimización del día dado."""
    return Visit.objects.exclude(id__in=unavailable_visit_ids(day))


def persist_optimization(day, vehicles, routes):
    """Persiste una optimización y sus rutas/paradas. Devuelve la instancia."""
    optimization = Optimization.objects.create(date=day)
    for route in routes:
        vehicle = vehicles[route.vehicle_id]
        optimization_route = OptimizationRoute.objects.create(
            optimization=optimization,
            vehicle=vehicle,
            start_minutes=route.start_minutes,
            end_minutes=route.end_minutes,
            total_distance_km=route.total_distance_km,
            total_duration_minutes=route.total_duration_minutes,
            geometry=route.geometry or None,
        )
        for index, stop in enumerate(route.stops, start=1):
            RouteStop.objects.create(
                route=optimization_route,
                visit=stop.visit,
                sequence=index,
                arrival_minutes=stop.arrival_minutes,
                departure_minutes=stop.departure_minutes,
            )
    return optimization
