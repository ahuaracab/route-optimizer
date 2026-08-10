from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from .services import RouteResult, TimedStop, to_minutes

HORIZON_MINUTES = 24 * 60


def _priority_penalty(priority):
    return 10_000_000 + 100_000 * priority


def solve(vehicles, visits, dist_km, time_min):
    """Resuelve el VRP (capacidad dual + ventanas horarias) con OR-Tools.

    Devuelve (rutas, visitas_no_asignadas). Las visitas se asignan por prioridad
    (penalización por no visitar) y la secuencia minimiza la distancia recorrida.
    """
    if not visits:
        return [], []

    depot_count = len(vehicles)
    visit_count = len(visits)
    node_count = depot_count + visit_count

    manager = pywrapcp.RoutingIndexManager(
        node_count, depot_count, list(range(depot_count)), list(range(depot_count))
    )
    routing = pywrapcp.RoutingModel(manager)

    def distance_cb(from_index, to_index):
        i, j = manager.IndexToNode(from_index), manager.IndexToNode(to_index)
        return int(round(dist_km[i][j] * 1000))

    routing.SetArcCostEvaluatorOfAllVehicles(routing.RegisterTransitCallback(distance_cb))

    def kg_cb(from_index):
        node = manager.IndexToNode(from_index)
        return 0 if node < depot_count else int(round(visits[node - depot_count].weight_kg or 0))

    def volume_cb(from_index):
        node = manager.IndexToNode(from_index)
        return 0 if node < depot_count else int(round(visits[node - depot_count].volume_l or 0))

    routing.AddDimensionWithVehicleCapacity(
        routing.RegisterTransitCallback(kg_cb),
        0,
        [int(v.capacity_kg) for v in vehicles],
        True,
        "CapacityKg",
    )
    routing.AddDimensionWithVehicleCapacity(
        routing.RegisterTransitCallback(volume_cb),
        0,
        [int(v.capacity_l) for v in vehicles],
        True,
        "CapacityL",
    )

    def time_cb(from_index, to_index):
        i, j = manager.IndexToNode(from_index), manager.IndexToNode(to_index)
        service = visits[j - depot_count].service_time_minutes or 0 if j >= depot_count else 0
        return int(round(time_min[i][j])) + service

    routing.AddDimension(
        routing.RegisterTransitCallback(time_cb),
        HORIZON_MINUTES,
        HORIZON_MINUTES,
        False,
        "Time",
    )
    time_dimension = routing.GetDimensionOrDie("Time")
    for vehicle_index, vehicle in enumerate(vehicles):
        start = to_minutes(vehicle.work_start)
        end = to_minutes(vehicle.work_end)
        time_dimension.CumulVar(routing.Start(vehicle_index)).SetRange(start, end)
        time_dimension.CumulVar(routing.End(vehicle_index)).SetRange(start, end)

    for visit_index, visit in enumerate(visits):
        index = manager.NodeToIndex(depot_count + visit_index)
        lb = to_minutes(visit.time_window_start) if visit.time_window_start else 0
        ub = to_minutes(visit.time_window_end) if visit.time_window_end else HORIZON_MINUTES
        time_dimension.CumulVar(index).SetRange(lb, ub)
        routing.AddDisjunction([index], _priority_penalty(visit.priority))

    search_parameters = pywrapcp.DefaultRoutingSearchParameters()
    search_parameters.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    search_parameters.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    if node_count > 50:
        search_parameters.time_limit.seconds = 3

    assignment = routing.SolveWithParameters(search_parameters)
    if assignment is None:
        return [], list(visits)

    routes, unassigned = _extract(routing, manager, assignment, vehicles, visits, dist_km, time_min)
    return routes, unassigned


def _extract(routing, manager, assignment, vehicles, visits, dist_km, time_min):
    depot_count = len(vehicles)
    sequences = {}
    for vehicle_index in range(depot_count):
        sequence = []
        index = routing.Start(vehicle_index)
        while not routing.IsEnd(index):
            node = manager.IndexToNode(index)
            if node >= depot_count:
                sequence.append(node - depot_count)
            index = assignment.Value(routing.NextVar(index))
        sequences[vehicle_index] = sequence

    routed_ids = {
        visits[visit_index].id for sequence in sequences.values() for visit_index in sequence
    }
    unassigned = [visit for visit in visits if visit.id not in routed_ids]

    routes = []
    for vehicle_index, vehicle in enumerate(vehicles):
        result = _materialize(vehicle, vehicle_index, sequences[vehicle_index], visits, dist_km, time_min, depot_count)
        if result is None:
            continue
        route, dropped = result
        for visit in dropped:
            if visit.id not in routed_ids:
                unassigned.append(visit)
                routed_ids.add(visit.id)
        if route.stops:
            routes.append(route)
    return routes, unassigned


def _materialize(vehicle, depot_node, sequence, visits, dist_km, time_min, depot_count):
    """Convierte la secuencia del solver en RouteResult con horarios reales por vehículo."""
    clock = to_minutes(vehicle.work_start)
    prev_node = depot_node
    stops = []
    dropped = []
    distance_km = 0.0

    for visit_index in sequence:
        visit = visits[visit_index]
        node = depot_count + visit_index
        arrival = clock + time_min[prev_node][node]
        if visit.time_window_start:
            arrival = max(arrival, to_minutes(visit.time_window_start))
        service = visit.service_time_minutes or 0
        lunch_start = to_minutes(vehicle.lunch_start)
        lunch_end = to_minutes(vehicle.lunch_end)
        if arrival < lunch_end and arrival + service > lunch_start:
            arrival = lunch_end
        if visit.time_window_end is not None and arrival > to_minutes(visit.time_window_end):
            dropped.append(visit)
            continue
        if arrival + service > to_minutes(vehicle.work_end):
            dropped.append(visit)
            continue
        stops.append(
            TimedStop(
                visit=visit,
                arrival_minutes=int(round(arrival)),
                departure_minutes=int(round(arrival + service)),
            )
        )
        distance_km += dist_km[prev_node][node]
        clock = arrival + service
        prev_node = node

    if not stops:
        return None

    distance_km += dist_km[prev_node][depot_node]
    start_minutes = to_minutes(vehicle.work_start)
    end_minutes = int(round(clock + time_min[prev_node][depot_node]))
    route = RouteResult(
        vehicle_id=vehicle.id,
        stops=stops,
        total_distance_km=distance_km,
        total_duration_minutes=end_minutes - start_minutes,
        start_minutes=start_minutes,
        end_minutes=end_minutes,
    )
    return route, dropped
