class Address:
    def __init__(self, user_id, full_address, label=None, city=None, address_id=None):
        self.address_id = address_id
        self.user_id = user_id
        self.full_address = full_address
        self.label = label
        self.city = city
