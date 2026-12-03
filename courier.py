class Courier:
    def __init__(self, contact, delivery_options=None, id_courier=None):
        self.id_courier = id_courier
        self.contact = contact
        self.delivery_options = delivery_options
