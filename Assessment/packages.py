# Imports from the standard library
import csv
from datetime import datetime
# Imports from my files
from chaining_hash_table import ChainingHashTable
from constants import SPECIFIC_TRUCK, DELAYED, LINKED_PACKAGE
from locations import Locations
from package import Package


class Packages:
    """
    This class is used to store information relating to a collection of packages. It does this by storing Package
    objects in the attribute hash_table using the ID values of the packages as their key.
    """
    def __init__(self, csv_file_path: str):
        self.hash_table = ChainingHashTable()
        self.linked_pkgs: list[set[int]] = []  # Sets that contain ids of packages that must be delivered together
        self.unlinked_pkgs: set[int] = set([])  # Set of Package IDs that are not in self.linked_pkgs
        self.truck_to_pkgs_map: dict[int:set[int]] = {}  # Sets where dict[i]: the pkg ids that need truck i+1
        self.deadlines: dict[datetime:set[int]] = {}  # Deadline is the key paired with the set of Package IDs
        self.delays: dict[datetime:set[int]] = {}  # Delay time is the key paired with the set of Package IDs

        with open(csv_file_path, 'r') as csv_file:
            csv_reader = csv.reader(csv_file)
            next(csv_reader)  # Skip the header row
            for row in csv_reader:
                new_package = Package(row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7])
                self.hash_table.insert(new_package.id, new_package)

        self._update_pkg_sets()

    def __iter__(self):
        yield from self.hash_table

    def size(self) -> int:
        """
        Get the number of Package objects stored in self.hash_table.
        :return: Count of Packages in hash table
        """
        return self.hash_table.size()

    def search(self, pkg_id: int) -> Package | None:
        """
        Access a Package object that is stored in hash_table via the package's ID.
        :param pkg_id: The ID of a Package object stored in self.hash_table
        :return: The Package object associated with the ID if found, else None.
        """
        return self.hash_table.search(pkg_id)

    def match_destinations(self, locations: Locations) -> bool:
        """
        Links Package objects to their destination
        :param locations: A Locations object that has a table of package destinations
        :return: False if any package's destination was not found in locations
        """
        for pkg_id, pkg in self.hash_table:
            try:
                destination = locations.get_loc(pkg.address)
            except ValueError:
                print(f"Package {pkg_id}'s address {pkg.address} was not found in the Locations object.")
                return False
            destination.add_package(pkg.id)
        return True

    def get_pkg_info(self, pkg_id: int, chosen_time: datetime) -> str | None:
        """
        Get a string containing a package's raw info and status at a given time.
        :param pkg_id: An ID value of a Package object stored in self.hash_table
        :param chosen_time: A datetime object
        :return: A string containing the package's ID, address, deadline, city, zip code, weight, and status.
        """
        pkg = self.search(pkg_id)

        # Return None if Package is not found
        if pkg is None:
            return None

        # Get the information as supplied by the data file
        pkg_info = [pkg.raw_info["PackageID"], pkg.raw_info["Address"], pkg.raw_info["Delivery Deadline"],
                    pkg.raw_info["City"], pkg.raw_info["Zip"], pkg.raw_info["Mass KILO"]]

        # Get the package's status
        if "delivered" in pkg.status and chosen_time >= pkg.status["delivered"]:
            pkg_info.append(f"Delivered by Truck {pkg.truck}, {pkg.status['delivered'].strftime('%I:%M %p')}")
        elif "en_route" in pkg.status and chosen_time >= pkg.status["en_route"]:
            pkg_info.append(f"En route via Truck {pkg.truck}")
        elif "available" in pkg.status and chosen_time >= pkg.status["available"]:
            pkg_info.append("At hub")
        else:
            pkg_info.append(f"Not yet available for delivery")

        # Convert list to string
        return_str = ", ".join(pkg_info)

        return return_str

    def _update_pkg_sets(self) -> None:
        """
        Update the attributes that hold the IDs of relevant packages. Namely linked_pkgs, unlinked_pkgs,
        truck_to_pkgs_map, deadlines, and delays.
        """
        linked_packages = []
        pkg_ids = set([])

        # Go through each package and update the appropriate attributes
        for pkg_id, pkg in self:
            pkg_ids.add(pkg_id)

            # Handle packages that have special requirements
            if pkg.note:
                if pkg.note[0] == LINKED_PACKAGE:  # linked_packages = [{20, 13, 15}, {14, 15, 19}, {16, 13, 19}]
                    linked_packages.append({pkg_id, *pkg.note[1]})
                elif pkg.note[0] == SPECIFIC_TRUCK:
                    if pkg.note[1] not in self.truck_to_pkgs_map:
                        self.truck_to_pkgs_map[pkg.note[1]] = {pkg_id}
                    else:
                        self.truck_to_pkgs_map[pkg.note[1]].add(pkg_id)
                elif pkg.note[0] == DELAYED:
                    if pkg.note[1] not in self.delays:
                        self.delays[pkg.note[1]] = {pkg_id}
                    else:
                        self.delays[pkg.note[1]].add(pkg_id)
            # Handle packages that must be delivered by a specified time, i.e. not "EOD".
            if pkg.deadline:
                if pkg.deadline not in self.deadlines:
                    self.deadlines[pkg.deadline] = {pkg_id}
                else:
                    self.deadlines[pkg.deadline].add(pkg_id)

        # Go through each set of linked packages and combine the sets that have overlaps
        # At this point, linked_packages = [{20, 13, 15}, {19, 14, 15}, {16, 19, 13}]
        i = 0
        while i < len(linked_packages):
            j = i + 1
            while j < len(linked_packages):
                if linked_packages[i].intersection(linked_packages[j]):
                    linked_packages[i].update(linked_packages[j])
                    linked_packages.pop(j)
                else:
                    j += 1
            i += 1
        # Now, linked_packages = [{13, 14, 15, 16, 19, 20}]

        self.linked_pkgs = linked_packages
        self.unlinked_pkgs = pkg_ids - set.union(*self.linked_pkgs)
