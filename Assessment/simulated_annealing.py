# Imports from the standard library
from math import exp
import random
# Imports from my files
from constants import MAX_ITERATIONS
from locations import Locations
from package_allocator import PackageAllocator
from packages import Packages
from utils import Weights


class SimulatedAnnealing:
    """
    Creates a delivery plan by iteratively creating PackageAllocator objects. It simulates the annealing process of
    metalwork. If a delivery plan would require fewer miles to execute, then it replaces the previous best plan. If it
    requires more miles, then it might still replace the previous best plan; the probability of this occurring goes down
    as the iterations continue (or as the metal cools down).
    """
    def __init__(self, packages: Packages, locations: Locations, initial_weights: Weights):
        self.packages = packages
        self.locations = locations
        self.weights = initial_weights
        self.best_routes = None
        self.best_mileage = float('inf')
        self.unique_routes_outcomes = set()  # Stores the resulting routes
        self.best_weights = self.weights

    @staticmethod
    def _perturb_weights(weights: Weights) -> Weights:
        """
        Randomly adjust the values provided in the namedtuple Weights
        :param weights: The collection of values to be perturbed
        :return: The collection of perturbed values
        """
        perturbed_weights = {}
        for field, value in weights._asdict().items():
            multiplier = random.uniform(0.5, 2.0)
            perturbed_weights[field] = value * multiplier
        return Weights(**perturbed_weights)

    def _update_best_plan(self, new_allocation: PackageAllocator, new_mileage: float, new_weights: Weights) -> None:
        """
        Update the class attributes that pertain to the PackageAllocator that involves the least travel distance.
        :param new_allocation: The PackageAllocator object that produced the best delivery plan
        :param new_mileage: The number of miles required to carry out the delivery plan
        :param new_weights: The weight values used in creating the PackageAllocator's delivery plan
        """
        self.best_routes = new_allocation
        self.best_mileage = new_mileage
        self.best_weights = new_weights

    def simulate(self) -> None:
        """
        This method is where the simulated annealing occurs. A PackageAllocator object is created in each iteration of a
        loop. If an object's delivery plan is possible to execute and is unique from the other plans that have been
        produced, the plan and its required travel distance is compared to the current best plan's distance. If the
        mileage is lower, then it replaces the previous best delivery plan. If its mileage is higher than that of the
        best plan, then it might replace the best plan anyway in an attempt to escape local mileage minima. The
        probability of a plan with higher mileage being accepted decreases as the iterations continue through
        temperature's cooling.
        """
        temperature = 20.0  # Initial temperature value, higher means more likely acceptance of worse plans
        alpha = 0.95  # Cooling rate, multiplied by temperature at the end of each iteration
        stale_counter = 0  # Counts the number of iterations since the last unique delivery plan
        max_stale_iterations = MAX_ITERATIONS * 0.2  # The number of fruitless iterations allowed before ending loop

        # Begin iterative creation of PackageAllocator objects
        for iteration in range(MAX_ITERATIONS):
            perturbed_weights = self._perturb_weights(self.best_weights)  # Slightly randomize package prioritization
            pkg_allocator = PackageAllocator(self.packages, self.locations, perturbed_weights)
            pkg_allocator.allocate_packages()  # Create the delivery routes

            # If the plan is unique and is possible to execute,
            if str(pkg_allocator.routes) not in self.unique_routes_outcomes and pkg_allocator.valid_routes():
                self.unique_routes_outcomes.add(str(pkg_allocator.routes))
                new_mileage = pkg_allocator.calculate_mileage()
                stale_counter = 0

                # If the new solution is better, update the best solution
                if new_mileage < self.best_mileage:
                    self._update_best_plan(pkg_allocator, new_mileage, perturbed_weights)
                else:  # Possibly accept it, even though it is worse, in the hopes of breaking out of local minima
                    delta = new_mileage - self.best_mileage
                    acceptance_probability = exp(-delta / temperature)
                    if random.random() < acceptance_probability:
                        self._update_best_plan(pkg_allocator, new_mileage, perturbed_weights)
            else:  # Iteration did not produce a new, valid delivery plan
                stale_counter += 1
                if stale_counter > max_stale_iterations:  # After a number of fruitless iterations, end simulation
                    break

            # Reduce the temperature, which reduces the chance of accepting worse solutions
            temperature = alpha * temperature
