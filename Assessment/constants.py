# This file provides a single location for various constants referenced throughout the program
NUM_DRIVERS = 2  # Number of available drivers
NUM_TRUCKS = 3  # Number of available trucks
AVG_SPEED = 18  # Average truck_need speed in miles per hour
MAX_PKGS_IN_TRUCK = 16  # Maximum capacity of a truck_need
MILEAGE_LIMIT = 140  # The maximum number of miles across all trucks
DELAYED = "delayed"  # Used in Package.note[0] to show that the package is delayed in getting to the hub
SPECIFIC_TRUCK = "specific_truck"  # Used in Package.note[0] to show that a specific truck_need is needed for delivery
LINKED_PACKAGE = "linked_package"  # Used in Package.note[0] to show that a pkg must share its route with specific pkgs
HUB_ADDRESS = "HUB"  # The 'address' of the shipping hub
MAX_ITERATIONS = 100  # The maximum number of iterations used in SimulatedAnnealing
