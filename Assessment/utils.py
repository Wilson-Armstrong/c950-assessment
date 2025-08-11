# Imports from the standard library
import re
from datetime import datetime, timedelta
from collections import namedtuple

# Creating the namedtuple that is used to store the weights that influence package allocation.
fields = ["distance_penalty", "shared_address", "linked_set", "max_deadline", "truck_need", "route_needs_truck",
          "route_other_truck"]
Weights = namedtuple("weights", fields)


def expand_directions(input_str: str) -> str:
    """
    Expands cardinal direction abbreviations (N, S, E, W) in the input string.
    :param input_str: The input string that may contain cardinal direction abbreviations.
    :returns: A string with cardinal direction abbreviations expanded.
    """

    directions = {
        r'\bN\b': "North",
        r'\bS\b': "South",
        r'\bE\b': "East",
        r'\bW\b': "West"
    }

    for abbreviation, direction in directions.items():
        input_str = re.sub(abbreviation, direction, input_str)

    return input_str


def time_to_datetime(time_str: str, offset: timedelta = None) -> datetime:
    """
    Convert a 12-hour format time string to a datetime object on an adjusted current date.
    :param time_str: Time string in the format "hh:mm am/pm"
    :param offset: An adjustment to be made to the base date
    :return: A datetime object representing the given time on the adjusted date
    """
    base_time = datetime.now()  # Get the current date

    # Adjust if offset provided
    if offset:
        base_time += offset

    date_str = base_time.strftime("%Y-%m-%d")  # Extract the date from the base time

    full_time_str = f"{date_str} {time_str}"  # Combine the date and time strings

    dt_str = datetime.strptime(full_time_str, "%Y-%m-%d %I:%M %p")  # Convert to a datetime object

    return dt_str
