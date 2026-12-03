from orderable import Orderable


class PackageItem(Orderable):
    """Row of table Package_Item + the MenuItems it contains (table Includes)."""

    def __init__(self, id=None, name="", price=0, description=None,
                 is_available=True, items=None):
        super().__init__(id, name, price, description, is_available)
        self.items = list(items) if items else []   # list[MenuItem]

    @property
    def kind(self) -> str:
        return "package"

    def order_detail_fields(self) -> dict:
        return {"item_id": None, "package_item_id": self.id}

    @property
    def contents_text(self) -> str:
        return ", ".join(i.name for i in self.items)
