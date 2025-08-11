# Imports from my files
from constants import DELAYED, SPECIFIC_TRUCK, LINKED_PACKAGE, NUM_TRUCKS
from package_allocator import PackageAllocator
from route import Route
from truck import Truck
from utils import time_to_datetime


class UserInterface:
    """
    This class uses text inputs and outputs to allow the user to examine a delivery plan contained within a
    PackageAllocator object. Options are selected by providing the corresponding number, and any further inputs are
    specified when the options needing them are chosen.
    """
    def __init__(self, package_allocator: PackageAllocator, trucks: list[Truck]):
        self.pkg_alloc = package_allocator
        self.trucks = trucks
        self.continue_conversation = True

    def start_conversation(self) -> None:
        """
        Initiates the conversation loop by presenting options and awaiting user's input.
        """
        self._print_options()
        while self.continue_conversation:
            print()
            choice = input("Enter your choice (1-5): ")

            match choice:
                case "1":
                    self._summary()
                case "2":
                    self._packages_at_time()
                case "3":
                    self._package_by_id()
                case "4":
                    self._truck_by_id()
                case "5":
                    self._exit()
                case _:
                    self._incorrect_choice()

    @staticmethod
    def _print_options() -> None:
        """
        Shows the options available to the user.
        """
        print("Select an option:")
        print("1. See a summary of all deliveries")
        print("2. Check status of packages at a specific time")
        print("3. Get information about a specific package by its ID")
        print("4. Get information about a specific truck by its ID")
        print("5. Exit")

    def _summary(self) -> None:
        """
        Prints summarizing information about the delivery plan.
        """
        print(f"{len(self.pkg_alloc.routes)} routes are used to deliver " +
              f"{self.pkg_alloc.packages.size()} packages to " + f"{self.pkg_alloc.locations.size()} destinations." +
              f"\nThe total distance of the delivery routes is {self.pkg_alloc.total_mileage:.2f} miles." +
              f"\nThe routes are carried out by {len(self.trucks)} delivery trucks.")
        for truck in self.trucks:
            print(f"Truck {truck.id}")
            for route in truck.routes:
                print(f"\t{route.departure_time.strftime('%I:%M %p')} - {route.return_time.strftime('%I:%M %p')}, " +
                      f"Mileage: {route.total_miles:.2f}, Cargo count: {len(route.cargo)}")

    def _packages_at_time(self) -> None:
        """
        For a specified time, outputs the delivery statuses of all packages. Package IDs are listed next to their
        delivery status.
        """
        # Get a specified time from the user
        while True:
            try:
                chosen_time_str = input("Please enter a time to check in the format 'h:mm am/pm' (e.g. 10:00 am): ")
                chosen_time = time_to_datetime(chosen_time_str)
                print()
                break
            except ValueError:
                print("Please provide a time input in the form of HH:MM xm, e.g. 12:00 am")

        # Get all package IDs and sorted
        pkg_ids = []
        for pkg_id, pkg in self.pkg_alloc.packages:
            pkg_ids.append(pkg_id)
        pkg_ids.sort()

        # Output the header line that describes the package information
        print("ID, Address, Deadline, City, Zip Code, Weight, Status, Delivery Time (If delivered)")

        # Output each package's information
        for pkg_id in pkg_ids:
            # Get and print package info
            print(self.pkg_alloc.packages.get_pkg_info(pkg_id, chosen_time))

    def _package_by_id(self) -> None:
        """
        Asks for the ID of a package and outputs information relevant to that package.
        """
        # Get Package ID from the user
        while True:
            try:
                pkg_id = int(input(f"Please enter the ID of the package (1 - {self.pkg_alloc.packages.size()}) : "))
                pkg = self.pkg_alloc.packages.search(int(pkg_id))
                if pkg:
                    print()
                    break
                else:
                    print(f"The value {pkg_id} is not the ID of a package in the system.")
            except ValueError:
                print("Please provide an integer input for the package's ID")

        # Find the truck that delivered the package
        truck_id = None
        for truck in self.trucks:
            for route in truck.routes:
                if pkg_id in route.cargo:
                    truck_id = truck.id
                    break
            if truck_id:
                break

        # Output the package's from the input file
        print("Raw data from CSV file: ", end="")
        raw_info = []
        for key, item in pkg.raw_info.items():
            raw_info.append(f"{key}: {item if item else 'None'}")
        print(", ".join(raw_info))

        # Output the information from the delivery plan
        print(f"It was delivered by truck {truck_id} to the address {pkg.address}.")
        if pkg.note and pkg.note[0] == DELAYED:
            print(f"It became ready for delivery at {pkg.status['available'].strftime('%I:%M %p')}.")
        print(f"It went out for delivery at {pkg.status['en_route'].strftime('%I:%M %p')}.")
        print(f"It arrived at its destination at {pkg.status['delivered'].strftime('%I:%M %p')}.")
        if pkg.deadline:
            print(f"It needed to be delivered by {pkg.deadline.strftime('%I:%M %p')}.")
        if pkg.note and pkg.note[0] != DELAYED:
            report_str = "It had the special requirement of "
            if pkg.note[0] == SPECIFIC_TRUCK:
                report_str += f"being delivered by truck {pkg.note[1]}."
            elif pkg.note[0] == LINKED_PACKAGE:
                report_str += f"being delivered alongside packages {', '.join(map(str, pkg.note[1]))}."
            print(report_str)

    def _truck_by_id(self) -> None:
        """
        Output the information relating to a specified truck and the route(s) assigned to it.
        """
        # Get the ID of the truck
        while True:
            try:
                truck_id = int(input(f"Please enter the ID of the truck (1 - {NUM_TRUCKS}): "))
                truck = self.trucks[truck_id - 1]
                if truck:
                    break
                else:
                    print(f"The value {truck_id} is not the ID of a truck.")
            except (IndexError, ValueError):
                print("Please provide an integer input for the truck's ID.\n")

        # Toggle outputting information for each stop on the route
        detailed_output = False
        detailed_choice = input(f"Do you want detailed information for each stop? (y/n): ")
        if detailed_choice in ['y', 'Y', 'yes', 'Yes', 'YES']:
            detailed_output = True

        # Output the truck's information
        print(f"Truck {truck_id} was assigned {len(truck.routes)} route(s) and travelled {truck.mileage:.2f} miles.")
        for i in range(len(truck.routes)):
            route = sorted(truck.routes, key=lambda x: x.departure_time)[i]
            print(f"Route {i + 1} began at {route.departure_time.strftime('%I:%M %p')}, and it ended at " +
                  f"{route.return_time.strftime('%I:%M %p')}. The route's distance was {route.total_miles:.2f} miles.")
            print(f"\tThe cargo had {len(route.cargo)} packages: {', '.join(map(str, sorted(route.cargo)))}")
            if detailed_output:  # Print information for each stop if the user indicated to do so
                self._print_route_stops(route, "\t")

    def _incorrect_choice(self) -> None:
        """
        Called when the user's input does not match any known option.
        """
        print("The input was not recognized as a valid input. Please try again.\n")
        self._print_options()

    def _exit(self) -> None:
        """
        Ends the conversation loop
        """
        print("Goodbye!")
        self.continue_conversation = False

    def _print_route_stops(self, route: Route, indent_str: str = "") -> None:
        """
        Prints the information of each stop of a route in the form of 'Stop W: Package(s) X delivered to Y at Z.'
        :param route: The route object containing the information to report
        :param indent_str: The string to precede each line of output.
        """
        # Create a dictionary of (address, time):list_of_pkg_ids
        delivery_dict = {}
        for pkg_id in route.cargo:
            pkg = self.pkg_alloc.packages.search(pkg_id)
            key = (pkg.address, pkg.status['delivered'])
            if key not in delivery_dict:
                delivery_dict[key] = []
            delivery_dict[key].append(pkg_id)

        # Output the stop information
        stop_num = 1
        for (address, time), pkg_ids in sorted(delivery_dict.items(), key=lambda x: x[0][1]):
            print(f"{indent_str}Stop {stop_num}: {time.strftime('%I:%M %p')}, Package(s) " +
                  f"{', '.join(map(str, sorted(pkg_ids)))} delivered to {address}.")
            stop_num += 1
