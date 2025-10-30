class HashTable:
    def __init__(self):
        self.MAX = 100
        self.arr = [None for i in range(self.MAX)]

    def get_hash(self, key):
        h = 0
        for char in key:
            h += ord(char)
        return h % self.MAX 
    
    def add(self, key, value):
        h = self.get_hash(key)
        self.arr[h] = value

    def get(self, key):
        h = self.get_hash(key)
        return self.arr[h]

    def __setitem__(self, key, value):
        h = self.get_hash(key)
        self.arr[h] = value

    def __getitem__(self, key):
        h = self.get_hash(key)
        return self.arr[h]
    
# Example usage
if __name__ == "__main__":  
    # creating the hash table object
    hash_table = HashTable()
    
    get_key = "march 21"
    hash_table.add("march 22", "Birthday")
    hash_table.add("march 20", "Birthday")
    hash_table.add("march 19", "Birthday")
    hash_table.add("march 21", "Birthday")
    print("updated array is \n", hash_table.arr)

    print(f"The hash for '{get_key}' is: {hash_table.get(get_key)}")

    print("now calling like a dictionary")

    hash_table["march 23"] = "Holiday"
    hash_table["march 24"] = "Off"
    print("updated array is \n", hash_table.arr)
    print(hash_table["march 20"])
