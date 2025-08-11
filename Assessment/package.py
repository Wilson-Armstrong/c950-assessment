# Imports from the standard library
from datetime import datetime
# Imports from my files
from constants import SPECIFIC_TRUCK, DELAYED, LINKED_PACKAGE
import utils


class Package:
    """
    This class stores the information related to a single package. The information provided to create the object is
    retained in raw_info, but the attributes used in creating the delivery plan are derived from that information.
    """
    def __init__(self, id_num: str, address: str, city: str, state: str, zip_code: str, deadline: str, weight: str,
                 note: str):
        # Store data from the csv file
        self.raw_info = {
            "PackageID": id_num,
            "Address": address,
            "City": city,
            "State": state,
            "Zip": zip_code,
            "Delivery Deadline": deadline,
            "Mass KILO": weight,
            "Special Notes": note
        }

        # Creating usable attributes from the raw info
        self.id = int(self.raw_info["PackageID"])
        self.address = utils.expand_directions(self.raw_info["Address"]) + " (" + self.raw_info["Zip"] + ")"
        if self.raw_info["Delivery Deadline"] == "EOD":
            self.deadline = None
        else:
            self.deadline = utils.time_to_datetime(self.raw_info["Delivery Deadline"])
        self.note = self._process_note(self.raw_info["Special Notes"])

        # Creating attributes that will be updated later
        self.truck = None
        self.status = {}

    def _process_note(self, note: str) -> tuple[str, int] | tuple[str, datetime] | tuple[str, set[int]] | None:
        """
        Processes a note's string into a tuple that is stored in self.note.
        :param note: A string describing a package's special requirement.
        :return: A tuple where the first item is a description of the requirement and the second item is
        the info needed for meeting the requirement.
        Examples:
        'Can only be on truck_need 2' -> ('specific_truck', 2)
        'Must be delivered with 15, 19' -> ('linked_package', {15, 19})
        """
        if note is None or note == "":  # No special note to update
            return None

        # Package requires a specified truck
        if note.startswith("Can only be on truck"):
            truck_num = int(note.split("truck ")[-1])
            return SPECIFIC_TRUCK, truck_num

        # Package will not be available at the hub until a specified time
        elif note.startswith("Delayed on flight---will not arrive to depot until"):
            time_info = note.split("until ")[-1].strip()
            time_object = utils.time_to_datetime(time_info)
            return DELAYED, time_object

        # Unique case where object does not have the correct address until a given time
        # Treated just as a delayed package would be handled
        elif note == "Wrong address listed":
            self.address = "410 South State St (84111)"
            time_object = utils.time_to_datetime("10:20 am")
            return DELAYED, time_object

        # Package must be delivered with other package(s)
        elif note.startswith("Must be delivered with"):
            note_info = note.removeprefix("Must be delivered with ")
            note_info = note_info.split(", ")
            linked_pkgs = set([int(i) for i in note_info])
            return LINKED_PACKAGE, linked_pkgs
