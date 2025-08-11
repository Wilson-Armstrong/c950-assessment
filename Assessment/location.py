class Location:
    """
    Holds the info of a package's destination such as its address, the distances to other locations, and the ids of
    packages being delivered to it.
    """
    def __init__(self, id_num: int, address: str, distances: list[float]):
        self.id = id_num
        self.address = address
        self.distances = distances  # A list of distances to other location objects with lower id values
        self.packages = set()

    def add_package(self, pkg_id: int) -> None:
        """
        Add a package's ID to the list if this location is the destination of the package.
        :param pkg_id: A package's ID
        """
        self.packages.add(pkg_id)
