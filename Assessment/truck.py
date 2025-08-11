# Imports from my files
from route import Route


class Truck:
    """
    This class represents the trucks that will carry out the routes of a delivery plan.
    """
    def __init__(self, id_num: int):
        self.id: int = id_num
        self.mileage: float = 0.0
        self.routes: list[Route] = []

    def __repr__(self):
        return f"Truck {self.id}: Mileage: {self.mileage:.2f} miles, Routes: {len(self.routes)}"

    def add_route(self, route: Route) -> None:
        """
        Assigns a Route object to this Truck and updates the Truck's attributes.
        :param route: A Route object that is part of a delivery plan.
        """
        self.routes.append(route)
        self.mileage += route.total_miles
        route.assigned_to_truck = True
        self.routes.sort(key=lambda x: x.departure_time)
