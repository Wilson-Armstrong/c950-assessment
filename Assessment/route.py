# Imports from the standard library
from datetime import datetime, timedelta
# Imports from my files
from constants import AVG_SPEED, MAX_PKGS_IN_TRUCK, HUB_ADDRESS, DELAYED, SPECIFIC_TRUCK
from location import Location
from locations import Locations
from package import Package
from packages import Packages
import utils


class Route:
    """
    This class represents the path that a truck will take in delivering its cargo. The IDs of the packages to be
    delivered are in the cargo attribute, and their order in the list is the order of their delivery.
    """
    def __init__(self, packages: Packages, locations: Locations):
        """
        Initialize the route object and enable it to access the Packages and Locations.
        :param packages: The Packages object that is being used for the program
        :param locations: The Locations object that is being used for the program
        """
        self.packages = packages
        self.locations = locations
        self.departure_time: datetime = utils.time_to_datetime("8:00 am")

        # Containers of package IDs
        self.cargo: list[int] = []
        self.delays: set[int] = set()
        self.deadlines: set[int] = set()

        # Route requirements
        self.truck_need: int | None = None
        self.earliest_deadline: datetime | None = None
        self.latest_delay: datetime | None = None

        # Route data
        self.assigned_to_truck = False
        self.return_time = None
        self.total_miles = None
        self.destinations = []
        self.leg_distances = []

    def __repr__(self):
        # General information of the route
        summary_str = (f"{self.departure_time.strftime('%I:%M %p')} - {self.return_time.strftime('%I:%M %p')}, " +
                       f"Mileage: {self.total_miles:.2f}, Size: {len(self.cargo)}, Cargo, {self.cargo}")

        # Add mention of any special requirements of the route
        if self.latest_delay or self.earliest_deadline or self.truck_need:
            constraint = ", Constraints: "
            constraint_list = []
            if self.latest_delay:
                constraint_list.append(f"Delayed until {self.latest_delay.strftime('%I:%M %p')}")
            if self.earliest_deadline:
                constraint_list.append(f"Deadline(s) from packages {self.deadlines} starting at " +
                                       f"{self.earliest_deadline.strftime('%I:%M %p')}")
            if self.truck_need:
                pkgs_need_truck = set()
                for pkg_id in self.cargo:
                    pkg = self.packages.search(pkg_id)
                    if pkg.note and pkg.note[0] == SPECIFIC_TRUCK:
                        pkgs_need_truck.add(pkg_id)
                constraint_list.append(f"Packages {pkgs_need_truck} need truck {self.truck_need}")
            constraint += ", ".join(constraint_list)
            summary_str += constraint

        return summary_str

    # Public methods # 

    def get_pkg_compatible_indexes(self, pkg_id: int) -> list[int]:
        """
        Finds the indexes in cargo that the Package can be inserted into while keeping all requirements possible.
        :param pkg_id: The ID of a Package object that is stored in self.packages
        :return: A list of indexes that can be used for inserting the Package. An empty list means that the Package is
        not compatible with the Route.
        """
        if not self.cargo:  # If there are no other packages, then the package is compatible
            return [0]

        compatible_indexes = []
        pkg = self._get_pkg(pkg_id)

        # Simpler compatibility checks
        if not self._is_pkg_compatible(pkg):
            return compatible_indexes

        # Simulate attempting deliveries with each possible pkg_id index in self.cargo
        starting_time = self.latest_delay if self.latest_delay else self.departure_time # Time each simulated route starts
        if pkg.note and pkg.note[0] == DELAYED and pkg.note[1] > starting_time:
            starting_time = pkg.note[1]

        # Simulate inserting the package each possible index of cargo
        for i in range(len(self.cargo) + 1):
            current_time = starting_time
            before_insert = self.cargo[:i]
            after_insert = self.cargo[i:]

            is_index_good = True
            previous_location = None
            for segment in [before_insert, [pkg_id], after_insert]:
                for temp_pkg_id in segment:
                    temp_pkg = self.packages.search(temp_pkg_id)

                    current_time = self._calculate_time_of_delivery(current_time, previous_location, temp_pkg.address)
                    previous_location = temp_pkg.address

                    # If temp_pkg's deadline missed, the index would not work
                    if temp_pkg.deadline and temp_pkg.deadline < current_time:
                        is_index_good = False
                        break

            if is_index_good:
                compatible_indexes.append(i)

        return compatible_indexes

    def add_pkg(self, pkg_id: int, potential_indexes: list[int]) -> bool:
        """
        Attempt to add a package's ID to this route's cargo.
        :param pkg_id: The ID of a Package object that is stored in self.packages.
        :param potential_indexes: A list of possible insertion points, likely provided by get_pkg_compatible_indexes.
        :return: True if ID was added to cargo, else False.
        """
        # Find the index that introduces the least amount of added distance to the route.
        best_index = self._find_best_index(pkg_id, potential_indexes)

        if best_index is not None:  # The best index could be 0, so it is needed to check for None explicitly
            self.cargo.insert(best_index, pkg_id)
            self._update_by_pkg_id(pkg_id)
            self._update_by_all_cargo()
            return True
        else:
            return False

    # Private methods #

    def _get_route_addresses(self) -> list[str]:
        """
        Get the address of each Location visited along the route.
        :return: A list of address strings
        """
        route_locations = [HUB_ADDRESS]  # Start at the shipping hub
        for cargo_id in self.cargo:  # Visit each package's destination
            pkg = self.packages.search(cargo_id)
            route_locations.append(pkg.address)
        route_locations.append(HUB_ADDRESS)  # Return to the shipping hub.
        return route_locations

    def _calculate_leg_distances(self, addresses: list[str]) -> list[float]:
        """
        Get the distances between each stop of the delivery route.
        :param addresses: The shipping hub's address, The addresses of each stop along the route, and the hub's address.
        :return: A list of the distances between each location visited along the route.
        """
        route_distances = []
        for i in range(len(addresses) - 1):
            leg_distance = self._get_distance(addresses[i], addresses[i + 1])
            route_distances.append(leg_distance)
        return route_distances

    def _calculate_time_of_delivery(self, current_time: datetime, prev_address: str, pkg_address: str) -> datetime:
        """
        Calculate the time a package would be delivered.
        :param current_time: The time that the truck begins leaving the preceding location.
        :param prev_address: The truck is coming from this location.
        :param pkg_address: The truck is heading to this location.
        :return: The datetime of when the truck will arrive at the package's destination.
        """
        prev_address = prev_address if prev_address else HUB_ADDRESS
        distance = self._get_distance(prev_address, pkg_address)
        num_hours, num_minutes = self._calculate_travel_time(distance)
        time_of_delivery = current_time + timedelta(hours=num_hours, minutes=num_minutes)
        return time_of_delivery

    @staticmethod
    def _calculate_travel_time(distance: float) -> tuple[int, int]:
        """
        Calculate the number of hours and minutes needed to travel a given distance
        :param distance: A float number of miles to travel
        :return: tuple(hours, minutes)
        """
        travel_time = distance / AVG_SPEED
        hours = int(travel_time)
        minutes_float = (travel_time * 60) % 60
        minutes = int(minutes_float)

        # Rounding up the number of minutes required to make the trip
        if minutes < minutes_float:
            minutes += 1
        if minutes == 60:
            hours += 1
            minutes = 0

        return hours, minutes

    def _find_best_index(self, pkg_id: int, indexes: list[int]) -> int | None:
        """
        Given a package's ID and a list of possible insertion points, determine which point would introduce the least
        additional travel distance to the route.
        :param pkg_id: ID value of a Package stored in self.Packages.
        :param indexes: A list of insertion points, likely from get_pkg_compatible_indexes.
        :return: The insertion point that introduces the least distance to the route.
        """
        package = self._get_pkg(pkg_id)
        route_locations = self._get_route_addresses()

        min_added_distance = float('inf')
        best_index = None

        # Of the potential indexes, find the one that adds the least distance to the route
        for i in indexes:
            # Info of the route before an insert
            old_distance = self._calculate_leg_distances(route_locations)[i]
            prev_address = route_locations[i]
            next_address = route_locations[i + 1]

            # If either address is the same as package's destination, then the added distance is 0.
            if prev_address == package.address or package.address == next_address:
                best_index = i
                break

            # Calculate how much distance is added by inserting at this index
            new_distance = (self._get_distance(prev_address, package.address) +
                            self._get_distance(package.address, next_address))
            added_distance = new_distance - old_distance

            # Check if the index is better than the current best
            if added_distance < min_added_distance:
                min_added_distance = added_distance
                best_index = i

        return best_index

    def _get_pkg(self, pkg_id: int) -> Package | None:
        """
        Access a Package object that is stored in self.packages by its ID.
        """
        return self.packages.search(pkg_id)

    def _get_loc(self, loc_address: str) -> Location | None:
        """
        Access a Location object that is stored in self.locations by its address.
        """
        return self.locations.get_loc(loc_address)

    def _get_distance(self, address1: str, address2: str) -> float | None:
        """
        Return the distance between two addresses that have associated Location objects stored in self.locations.
        :param address1: The address of a Location object that is stored in self.locations.
        :param address2: The address of a Location object that is stored in self.locations.
        :return: The number of miles required to travel between the two addresses.
        """
        return self.locations.get_distance(address1, address2)

    def _is_pkg_compatible(self, pkg: Package) -> bool:
        """
        Checks if the Packages requirements are compatible with the route's existing requirements.
        :param pkg: A Package object
        :return: True if all requirements are compatible, else False
        """
        # Is there room in the route's cargo?
        if len(self.cargo) >= MAX_PKGS_IN_TRUCK:
            return False

        # Does the package require a different truck_need?
        if pkg.note and pkg.note[0] == SPECIFIC_TRUCK and self.truck_need and pkg.note[1] != self.truck_need:
            return False

        # Does the package have a deadline that is before the route's last delay?
        if pkg.deadline and self.latest_delay and pkg.deadline < self.latest_delay:
            return False

        # Does the package have a delay that is after any of the route's deadlines?
        if pkg.note and pkg.note[0] == DELAYED and self.earliest_deadline:
            if pkg.note[1] > self.earliest_deadline:
                return False

            for deadline_pkg_id in self.deadlines:
                deadline_pkg = self._get_pkg(deadline_pkg_id)
                if pkg.note[1] > deadline_pkg.deadline:
                    return False

        return True

    def _update_by_all_cargo(self) -> None:
        """
        Updates Route's attributes based on all Package IDs in the cargo list.
        Updated attributes: destinations, leg_distances, return_time, total_miles
        """
        # If there aren't any IDs in the cargo, then there's nothing to cause an update
        if not self.cargo:
            return

        # destinations, a list of each destination's address in the order of visiting them
        route_addresses = self._get_route_addresses()
        addresses_without_consecutive_duplicates = [route_addresses[0]]
        for i in range(1, len(route_addresses)):
            if route_addresses[i] != route_addresses[i - 1]:
                addresses_without_consecutive_duplicates.append(route_addresses[i])
        self.destinations = addresses_without_consecutive_duplicates

        # leg_distances, a list of the distances between each address visited in the route
        self.leg_distances = self._calculate_leg_distances(self.destinations)

        # return_time, the datetime of when a truck_need will have returned to the hub after delivering cargo
        finish_time = self.departure_time
        for i in range(len(self.destinations) - 1):
            finish_time = self._calculate_time_of_delivery(finish_time, self.destinations[i], self.destinations[i + 1])
        self.return_time = finish_time

        # total_miles, the number of miles needed to deliver the cargo, including leaving from and returning to the hub
        self.total_miles = sum(self.leg_distances)

    def _update_by_pkg_id(self, pkg_id: int) -> None:
        """
        Updates the route's information based on a Package object
        :param pkg_id: The ID of a Package object that is stored in self.packages
        """
        pkg = self._get_pkg(pkg_id)

        # Add package with delay to route.delays and update route's latest delay
        if pkg.note and pkg.note[0] == DELAYED:
            self.delays.add(pkg_id)
            if not self.latest_delay or pkg.note[1] > self.latest_delay:
                self.latest_delay = pkg.note[1]
                if self.departure_time < self.latest_delay:
                    self.departure_time = self.latest_delay

        # Add packages with deadlines to route.deadlines and update route's earliest deadline
        if pkg.deadline:
            self.deadlines.add(pkg_id)
            if not self.earliest_deadline or pkg.deadline < self.earliest_deadline:
                self.earliest_deadline = pkg.deadline

        # Updating if the route needs a specific truck_need
        if not self.truck_need and pkg.note and pkg.note[0] == SPECIFIC_TRUCK:
            self.truck_need = pkg.note[1]

    def update_pkgs_status(self) -> None:
        """
        Update each Package's status attributes with the appropriate datetime values. Starting with the Route's
        departing time as the current time, each package is handled in the order of delivery. These fields are not used
        in the creation of the route, so it can be called at the end of the process.
        """
        current_time = self.departure_time
        previous_address = HUB_ADDRESS
        for pkg_id in self.cargo:
            pkg = self._get_pkg(pkg_id)

            # The time that the package is at the hub and available to go out for delivery
            if pkg.note and pkg.note[0] == DELAYED:
                pkg.status["available"] = pkg.note[1]
            else:
                pkg.status["available"] = utils.time_to_datetime("12:00 am")

            # The time that the package went out for delivery
            pkg.status["en_route"] = self.departure_time

            # The time that the package reached its destination
            delivery_time = self._calculate_time_of_delivery(current_time, previous_address, pkg.address)
            pkg.status["delivered"] = delivery_time
            previous_address = pkg.address
            current_time = delivery_time
