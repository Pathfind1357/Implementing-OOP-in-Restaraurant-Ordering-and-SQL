from orderable import Orderable


class MenuItem(Orderable):
    """Row of table Menu_Item."""

    def __init__(self, id=None, name="", price=0, description=None, image=None,
                 category=None, is_available=True, is_fav_food=False):
        super().__init__(id, name, price, description, is_available)
        self.image = image
        self.category = category
        self.is_fav_food = bool(is_fav_food)

    @property
    def kind(self) -> str:
        return "menu_item"

    def order_detail_fields(self) -> dict:
        return {"item_id": self.id, "package_item_id": None}
