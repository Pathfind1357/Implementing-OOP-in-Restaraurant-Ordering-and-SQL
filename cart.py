from decimal import Decimal, ROUND_HALF_UP

TAX_RATE = Decimal("0.11")   # team decision: 11%. The only place the rate is defined.


def calc_tax(sub_total, rate=TAX_RATE) -> Decimal:
    """Tax rounded to whole rupiah. Used by the cart, checkout and order saving."""
    return (Decimal(sub_total) * Decimal(rate)).quantize(Decimal(1), rounding=ROUND_HALF_UP)


class CartError(Exception):
    pass


class CartItem:
    def __init__(self, orderable, quantity=1, notes=""):
        self.orderable = orderable
        self.quantity = quantity
        self.notes = notes or ""

    @property
    def key(self):
        return (self.orderable.kind, self.orderable.id)

    @property
    def unit_price(self) -> Decimal:
        return self.orderable.price

    @property
    def subtotal(self) -> Decimal:
        return self.unit_price * self.quantity

    def to_order_line(self) -> dict:
        """One dict per Order_Details row."""
        line = dict(self.orderable.order_detail_fields())
        line.update({
            "unit_price": self.unit_price,
            "quantity": self.quantity,
            "notes": self.notes or None,
        })
        return line


class Cart:
    def __init__(self):
        self._items = {}   # key -> CartItem (keeps insertion order)

    # ---- modify ----
    def add(self, orderable, quantity=1, notes=""):
        if not orderable.is_available:
            raise CartError(f"'{orderable.name}' is not available right now.")
        if quantity < 1:
            raise CartError("Quantity must be at least 1.")
        key = (orderable.kind, orderable.id)
        if key in self._items:
            item = self._items[key]
            item.quantity += quantity
            if notes:
                item.notes = notes
        else:
            item = CartItem(orderable, quantity, notes)
            self._items[key] = item
        return item

    def set_quantity(self, key, quantity):
        if key not in self._items:
            raise CartError("Item is not in the cart.")
        if quantity <= 0:
            self.remove(key)
        else:
            self._items[key].quantity = quantity

    def remove(self, key):
        self._items.pop(key, None)

    def clear(self):
        self._items.clear()

    # ---- read ----
    def get(self, key):
        return self._items.get(key)

    @property
    def items(self):
        return list(self._items.values())

    @property
    def is_empty(self) -> bool:
        return not self._items

    @property
    def count(self) -> int:
        return sum(i.quantity for i in self._items.values())

    @property
    def sub_total(self) -> Decimal:
        return sum((i.subtotal for i in self._items.values()), Decimal(0))

    def tax(self, rate=TAX_RATE) -> Decimal:
        return calc_tax(self.sub_total, rate)

    def total(self, rate=TAX_RATE) -> Decimal:
        return self.sub_total + self.tax(rate)

    def to_order_lines(self):
        return [i.to_order_line() for i in self._items.values()]
