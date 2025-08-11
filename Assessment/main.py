"""
WGU Student ID: 009475183
Name: Wilson Armstrong
Email: warms29@wgu.edu
"""

# Imports from the standard library
import random
# import time  # Used if not setting a specific random seed
# Imports from my files
from constants import NUM_TRUCKS
from locations import Locations
from packages import Packages
from simulated_annealing import SimulatedAnnealing
from truck import Truck
from user_interface import UserInterface
from utils import Weights

# Setting the seed
# seed_value = int(time.time())  # Uncomment the import time to use this line
seed_value = 2  # Used for testing
random.seed(seed_value)

"""
Step 1: Read in the data
"""

# Read in package and location data
packages = Packages("Resource Files/WGUPS Package File.csv")
locations = Locations("Resource Files/WGUPS Distance Table.csv")

# Connecting Package objects to the Location objects that are their destinations, and vice versa
packages.match_destinations(locations)  # Updates attributes Package.destination and Location.packages

"""
Step 2: Create the delivery routes
"""

# Declaring the initial weights that will be used in prioritizing packages for assignment to delivery routes
initial_weights = Weights(shared_address=100, linked_set=50, max_deadline=500, truck_need=20, route_needs_truck=30,
                          route_other_truck=100, distance_penalty=10)

# Creating the delivery plan through a Simulated Annealing algorithm
annealing_algorithm = SimulatedAnnealing(packages, locations, initial_weights)
annealing_algorithm.simulate()
best_allocation = annealing_algorithm.best_routes

"""
Step 3: Assign the routes to the deliver trucks
"""

# Initialize trucks, trucks[i] is a Truck object with an ID of i + 1
trucks = [Truck(i + 1) for i in range(NUM_TRUCKS)]

# Assign routes with specific truck requirements
for route in best_allocation.routes:
    if route.truck_need:
        trucks[route.truck_need - 1].add_route(route)
        for pkg_id in route.cargo:
            pkg = packages.search(pkg_id)
            pkg.truck = route.truck_need

# Get the list of unassigned routes and sort by departure_time
unassigned_routes = [route for route in best_allocation.routes if not route.truck_need]
unassigned_routes.sort(key=lambda r: r.departure_time)

# Distribute the remaining routes
for route in unassigned_routes:
    # Find the truck with the fewest routes assigned
    least_loaded_truck = min(trucks, key=lambda t: len(t.routes))
    least_loaded_truck.add_route(route)
    for pkg_id in route.cargo:
        pkg = packages.search(pkg_id)
        pkg.truck = least_loaded_truck.id

"""
Step 4: Interface with the user
"""

# Start the user interface
user_interface = UserInterface(best_allocation, trucks)
user_interface.start_conversation()


