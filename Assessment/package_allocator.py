# Imports from my files
from constants import MAX_PKGS_IN_TRUCK, NUM_TRUCKS, NUM_DRIVERS, SPECIFIC_TRUCK
from locations import Locations
from packages import Packages
from route import Route
from utils import Weights


class PackageAllocator:
    """
    This class assigns the package IDs from a Packages object to the cargo attribute of Route objects. Route objects
    are created until all IDs are assigned.
    """
    def __init__(self, packages: Packages, locations: Locations, weights: Weights):
        self.packages = packages
        self.locations = locations
        self.routes: list[Route] = []
        self.weights: Weights = weights
        self.total_mileage = 0.0

    def __repr__(self):
        total_mileage = 0.0
        for route in self.routes:
            total_mileage += route.total_miles
            pass
        return f"{len(self.routes)} routes totaling {total_mileage:.2f} miles"

    def allocate_packages(self) -> None:
        """
        Takes all IDs found in self.packages and assigns them to compatible Route objects. The created Route objects are
        then stored in self.routes.
        """
        # Get all package IDs stored in the Packages object.
        unallocated_pkgs = set([pkg_id for pkg_id, pkg in self.packages])

        # Assign the IDs to Route objects.
        while unallocated_pkgs:  # While there are packages that have not been assigned to a route, make more routes.
            new_route = Route(self.packages, self.locations)
            incompatible_pkgs = set()  # IDs of packages that are incompatible with the route to avoid rechecking.

            # Add a package (or a set of linked packages) until route's cargo is full or no compatible packages remain.
            while unallocated_pkgs - incompatible_pkgs and len(new_route.cargo) < MAX_PKGS_IN_TRUCK:
                # Use weights to evaluate each package's priority for allocation to this route.
                pkgs_scores = [(pkg_id, self._calculate_priority_score(pkg_id, new_route)) for pkg_id in
                               unallocated_pkgs - incompatible_pkgs]
                pkgs_scores.sort(key=lambda x: x[1], reverse=True)

                # In descending order of priority scores, attempt to assign packages to the route. After a successful
                # assignment, go back to reevaluate remaining packages' priority scores.
                for pkg_id, pkg_score in pkgs_scores:
                    # If pkg is in a linked group, handle the whole group
                    if any(pkg_id in s for s in self.packages.linked_pkgs):
                        if self._handle_linked_pkg(pkg_id, new_route, unallocated_pkgs, incompatible_pkgs):
                            break
                    if self._handle_unlinked_pkg(pkg_id, new_route, unallocated_pkgs, incompatible_pkgs):
                        break

            # Record the route
            new_route.update_pkgs_status()
            self.routes.append(new_route)

    def calculate_mileage(self) -> float:
        """
        Get the number of miles travelled in carrying out every route in the delivery plan.
        :return: The sum of each Route's mileage.
        """
        self.total_mileage = 0.0
        for route in self.routes:
            self.total_mileage += route.total_miles
        return self.total_mileage

    def _handle_linked_pkg(self, pkg_id: int, new_route: Route, unallocated_pkgs: set[int],
                           incompatible_pkgs: set[int]) -> bool:
        """
        Attempt to add a group of packages that must all be delivered by th same route to this route.
        :param pkg_id: An ID of a package that is in a group of linked packages.
        :param new_route: Route object that will potentially deliver the package group.
        :param unallocated_pkgs: The set of package IDs that are yet to be assigned to a Route.
        :param incompatible_pkgs: The set of package IDs that have been found to be incompatible with new_route.
        :return: True if the package group was successfully assigned to the Route, else False
        """
        # Get the package group that contains pkg_id. If no group is found, abandon assignment attempt.
        for pkg_set in self.packages.linked_pkgs:
            if pkg_id in pkg_set:
                linked_set = pkg_set
                break
        else:
            return False

        # Check if the packages can be assigned to the route.
        if len(linked_set) + len(new_route.cargo) <= MAX_PKGS_IN_TRUCK:
            # Ensure that each package's requirements are compatible with the route's existing requirements
            for linked_pkg_id in linked_set:
                compatible_indexes = new_route.get_pkg_compatible_indexes(linked_pkg_id)
                if not compatible_indexes:
                    incompatible_pkgs.update(linked_set)  # Add the packages to the set of IDs to ignore for this route.
                    return False
            else:  # If every package in the group is compatible with the route, add the group to the Route's cargo
                for linked_pkg_id in linked_set:
                    insert_indexes = new_route.get_pkg_compatible_indexes(linked_pkg_id)
                    new_route.add_pkg(linked_pkg_id, insert_indexes)
                unallocated_pkgs -= linked_set  # Remove the packages from the set of remaining IDs
                return True

    @staticmethod
    def _handle_unlinked_pkg(pkg_id: int, new_route: Route, unallocated_pkgs: set[int], incompatible_pkgs: set[int]) \
            -> bool:
        """
        If a package is not a part of a group of linked packages, attempt to add the package's ID to the Route's cargo.
        :param pkg_id: The ID of a Package object that is stored in self.packages
        :param new_route: The Route that will potentially deliver the package to its destination.
        :param unallocated_pkgs: The set of package IDs that are yet to be assigned to a Route.
        :param incompatible_pkgs: The set of package IDs that have been found to be incompatible with new_route.
        :return: True if the package was successfully assigned to the Route, else False
        """
        # Get the potential insertion points for the package
        compatible_indexes = new_route.get_pkg_compatible_indexes(pkg_id)

        if compatible_indexes:  # The Package is compatible with this Route.
            new_route.add_pkg(pkg_id, compatible_indexes)
            unallocated_pkgs.remove(pkg_id)
            return True
        else:  # If there are no possible insertion points, then the package is incompatible with this Route.
            incompatible_pkgs.add(pkg_id)
            return False

    def _calculate_priority_score(self, pkg_id: int, route: Route) -> float:
        """
        Evaluate a Package object's priority to be allocated to a specified Route's cargo.
        :param pkg_id: The ID of a Package object stored in self.packages
        :param route: The Route that will potentially deliver the package to its destination.
        :return: A numeric representation of the Package object's fitness to be assigned to the Route's cargo.
        """
        score = 0
        pkg = self.packages.search(pkg_id)

        # Incentivize adding packages that add less distance into the route
        if route.cargo:
            added_distance = self._get_min_pkg_cargo_distance(pkg_id, route)
            score -= added_distance * self.weights.distance_penalty

        # Check if package is going to an address that is already being delivered to by route
        if pkg.address in [self.packages.search(cargo_pkg_id).address for cargo_pkg_id in route.cargo]:
            score += self.weights.shared_address

        # Check if the package is part of a group of packages that need to be delivered together
        for linked_set in self.packages.linked_pkgs:
            if pkg_id in linked_set:
                score += self.weights.linked_set
                break

        # Check if the package has a deadline and value earlier deadlines more
        if pkg.deadline:
            time_remaining = (pkg.deadline - route.departure_time).total_seconds()
            score += max(0, self.weights.max_deadline - time_remaining / 60)

        # Check if the package requires a specific truck, and then check if the route also needs that truck
        if pkg.note and pkg.note[0] == SPECIFIC_TRUCK:
            score += self.weights.truck_need
            if route.truck_need:  # Route already needs a specific truck
                if route.truck_need == pkg.note[1]:  # Route and package need the same truck
                    score += self.weights.route_needs_truck
                else:  # Package requires a truck that is different from the one needed by the route
                    score -= self.weights.route_other_truck

        return score

    def _get_min_pkg_cargo_distance(self, pkg_id: int, route: Route) -> float:
        """
        Get the minimum distance a package is from the destinations that are already being visited in this Route.
        :param pkg_id: The ID of a Package object stored in self.packages
        :param route: The Route that will potentially deliver the package to its destination.
        :return: The distance between the package's destination and the closest destination needed by route's cargo.
        """
        pkg_destination = self.packages.search(pkg_id).address  # Get the package's address
        minimum_distance = float("inf")  # Initialize a high minimum

        # Compare the distance
        for cargo_pkg_id in route.cargo:
            cargo_destination = self.packages.search(cargo_pkg_id).address
            # If the destinations are the same, then that is the minimum distance.
            if cargo_destination == pkg_destination:
                return 0.0
            distance = self.locations.get_distance(pkg_destination, cargo_destination)
            if minimum_distance > distance:
                minimum_distance = distance

        return minimum_distance

    def valid_routes(self) -> bool:
        """
        Determines if the created routes can be carried out with the given number of drivers and trucks.
        :return: False if more than the maximum number of routes are active at a time.
        """
        # Sort routes by departure_time
        sorted_routes = sorted(self.routes, key=lambda r: r.departure_time)

        # List to keep track of active routes
        active_routes = []

        # Maximum number of active routes allowed at any time
        max_active = min(NUM_DRIVERS, NUM_TRUCKS)

        for route in sorted_routes:
            # Remove routes that have already returned before the current route's departure time
            active_routes = [r for r in active_routes if r.return_time > route.departure_time]

            # Routes are not compatible if multiple active routes require the same truck
            if route.truck_need:
                for active_route in active_routes:
                    if active_route.truck_need and active_route.truck_need == route.truck_need:
                        return False

            # Add the current route to active routes
            active_routes.append(route)

            # If number of active routes exceeds the maximum, return False
            if len(active_routes) > max_active:
                return False

        # If all routes are processed without exceeding the maximum active routes, return True
        return True
