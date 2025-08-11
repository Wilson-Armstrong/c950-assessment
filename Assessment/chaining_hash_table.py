# Modified from code in C950 - Webinar-1 - Let’s Go Hashing - Complete Python Code
# https://srm--c.vf.force.com/apex/coursearticle?Id=kA03x000000e1fuCAA requires WGU account

from typing import Optional


class ChainingHashTable:
    """
    A hash table class that uses chaining. It also keeps track of the number of insert items.
    """

    def __init__(self, initial_capacity: int = 10) -> None:
        """
        Constructor with optional initial capacity parameter.
        Assigns all buckets with an empty list.
        :param initial_capacity: The number of buckets to have in the table
        """
        self.count = 0  # Number of items across all buckets
        self.table = [[] for _ in range(initial_capacity)]  # Create initial_capacity buckets

    def __iter__(self) -> tuple[object, any]:
        """
        Yield all key-item pairs stored in the hash table. Iterates through each bucket in the table and then through
        each key-item pair in the bucket.
        Note: The order in which key-item pairs are yielded depends on the key and the state of the table, not the
        insertion order.
        :return: The tuple (key, item)
        """
        for bucket in self.table:
            for key_item in bucket:
                yield key_item

    def insert(self, key: object, item: any) -> bool:
        """
        Insert a key-item pair into the hash table.

        If the key already exists in the hash table, this method updates its associated item.
        If the key doesn't exist, a new key-item pair is added.

        :param key: The key associated with the item. The key is used to determine the bucket location.
        :param item: The item to be stored in the hash table.
        :return: True if the key already existed and its item was updated. False if a new key-item pair was added.
        """

        bucket = hash(key) % len(self.table)
        bucket_list = self.table[bucket]

        # Update key if it is already in the bucket
        for key_item in bucket_list:
            if key_item[0] == key:
                key_item[1] = item
                return True

        # If not, insert the item to the end of the bucket list.
        key_item = [key, item]
        bucket_list.append(key_item)
        self.count += 1
        return False

    def search(self, key: object) -> Optional[any]:
        """
        Searches for an item with matching key in the hash table.
        :param key: A unique identifier associated with the item.
        :return: the item if found, or None if not found
        """
        # get the bucket list where this key would be.
        bucket = hash(key) % len(self.table)
        bucket_list = self.table[bucket]
        # print(bucket_list)

        # search for the key in the bucket list
        for key_item in bucket_list:
            if key_item[0] == key:
                return key_item[1]  # item
        return None

    def remove(self, key: object) -> bool:
        """
        Removes an item with matching key from the hash table. If the item is removed, count is decremented
        :param key: A unique identifier associated with the item.
        :return: True if key was found and item removed, else False
        """

        # get the bucket list where this item will be removed from.
        bucket = hash(key) % len(self.table)
        bucket_list = self.table[bucket]

        # remove the item from the bucket list if it is present.
        for key_item in bucket_list:
            if key_item[0] == key:
                bucket_list.remove([key_item[0], key_item[1]])
                self.count -= 1
                return True

        return False  # key not found in table

    def size(self) -> int:
        """
        Get the number of items in the hash table across all buckets.
        :return: The number of items in the hash table
        """
        return self.count
