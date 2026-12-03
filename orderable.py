"""Orderable: abstract base class for anything that can go into the cart
(a single MenuItem or a PackageItem)."""
from abc import ABC, abstractmethod
from decimal import Decimal


def format_rupiah(value) -> str:
    """12000 -> 'Rp 12.000'"""
    return "Rp " + f"{int(Decimal(value)):,}".replace(",", ".")


class Orderable(ABC):
    def __init__(self, id=None, name="", price=0, description=None, is_available=True):
        self.id = id
        self.name = name
        self.price = Decimal(price)
        self.description = description
        self.is_available = bool(is_available)

    @property
    @abstractmethod
    def kind(self) -> str:
        """'menu_item' or 'package' (used as part of the cart key)."""

    @abstractmethod
    def order_detail_fields(self) -> dict:
        """Columns for Order_Details: exactly one of item_id / package_item_id
        is set, the other is None (matches chk_details_one_of)."""

    @property
    def price_text(self) -> str:
        return format_rupiah(self.price)

    def __repr__(self):
        return f"<{self.__class__.__name__} id={self.id} name={self.name!r} price={self.price}>"
