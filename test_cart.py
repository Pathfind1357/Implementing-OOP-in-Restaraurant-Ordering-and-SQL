"""python test_cart.py  -> tests Cart logic without DB or GUI."""
from decimal import Decimal
from cart import Cart, CartError
from menu_item import MenuItem
from package_item import PackageItem

nasi = MenuItem(1, "Nasi Goreng", 28000)
teh = MenuItem(2, "Es Teh", 6000)
habis = MenuItem(3, "Habis", 1000, is_available=False)
paket = PackageItem(1, "Paket Hemat", 32000, items=[nasi, teh])

c = Cart()
c.add(nasi, 2, "pedas")
c.add(nasi, 1)                       # merges -> qty 3
c.add(paket)
assert c.get(("menu_item", 1)).quantity == 3 and c.count == 4
assert c.sub_total == Decimal(3 * 28000 + 32000)
assert c.tax() == Decimal(round(116000 * 0.11)) and c.total() == c.sub_total + c.tax()

lines = c.to_order_lines()
assert lines[0] == {"item_id": 1, "package_item_id": None, "unit_price": Decimal(28000),
                    "quantity": 3, "notes": "pedas"}
assert lines[1]["item_id"] is None and lines[1]["package_item_id"] == 1   # chk_details_one_of

for bad in (lambda: c.add(habis), lambda: c.add(teh, 0)):
    try:
        bad(); raise SystemExit("should have failed")
    except CartError:
        pass

c.set_quantity(("package", 1), 0)
assert c.get(("package", 1)) is None
c.clear(); assert c.is_empty
print("All cart tests passed")
