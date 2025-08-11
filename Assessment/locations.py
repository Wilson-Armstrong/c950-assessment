# Imports from the standard library
import csv
from typing import Optional
# Imports from my files
from chaining_hash_table import ChainingHashTable
from location import Location
import utils


class Locations:
    """
    Class for storing and retrieving location information.
    Locations are loaded from a CSV and stored in a hash table.
    """

    def __init__(self, csv_file_path: str):
        self.hash_table = ChainingHashTable()

        with open(csv_file_path, 'r') as csv_file:
            csv_reader = csv.reader(csv_file)
            for row in csv_reader:
                id_num = self.hash_table.size() + 1  # The nth location added will have an id value of n - 1.
                # The first cell contains the location's "address (zip code)".
                address_str = utils.expand_directions(row[0].strip())  # N, S, E, W -> North, South, East, West
                # Convert the remaining cells into a list of distances.
                distance_list = []
                for cell in row[1:]:
                    if cell:
                        distance_list.append(float(cell))
                # Create the Location object and add it to the hash table
                new_location = Location(id_num, address_str, distance_list)
                self.hash_table.insert(address_str, new_location)

    def __iter__(self):
        yield from self.hash_table

    def size(self) -> int:
        """
        Get the number of Location objects stored in hash_table.
        :return: The number of Location objects in hash_table.
        """
        return self.hash_table.size()

    def get_loc(self, address: str) -> Optional[Location]:
        """
        Returns the Location object that is associated with an address
        :param address: A string following the pattern "street_address (zip_code)"
        :return: A Location object with a matching address from the hash table, or None
        """
        return self.hash_table.search(address)

    def get_distance(self, address1: str, address2: str) -> Optional[float]:
        """
        Get the distance between two addresses.
        :return: Distance between two locations
        """
        # If same location, then no distance between addresses.
        if address1 == address2:
            return 0.0

        # Get the Location objects.
        loc1 = self.get_loc(address1)
        loc2 = self.get_loc(address2)

        # If either Location object is not found, then do not return a distance.
        if loc1 is None or loc2 is None:
            return None

        # Find the distance through the Location object with the larger ID value.
        if loc1.id > loc2.id:
            return loc1.distances[loc2.id - 1]
        else:
            return loc2.distances[loc1.id - 1]

    # Unused in the final version of this project, but it could be helpful if revisited.
    def get_closest_loc(self, address: str, addresses: list[str]) -> Optional[str]:
        """
        Select the address that is closest to a location.
        :param address: The address of a location in hash_table.table
        :param addresses: A list of addresses of location objects that are in hash_table.table
        :return: Address of nearest location object
        """
        if len(addresses) == 0:
            return None
        distances = []
        for loc in addresses:
            distances.append(self.get_distance(address, loc))
        min_distance = min(distances)
        min_index = distances.index(min_distance)
        return addresses[min_index]
