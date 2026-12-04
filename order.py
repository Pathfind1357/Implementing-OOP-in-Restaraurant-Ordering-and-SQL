


from cart import calc_tax

# One status list, as written in the report (Orders.status).
ORDER_STATUSES = ("pending", "confirmed", "preparing", "delivering", "completed", "cancelled")


# ======================================================================
# order_repository.py
# ======================================================================

class OrderRepository:
    STATUSES = ORDER_STATUSES

    def __init__(self, conn):
        self.conn = conn

    # ---------- PLACE ORDER ----------
    def place_order(self, customer_id, cart_items, address_id, courier_id,
                    payment, delivery_fee=0):
        """
        cart_items: list of dict
            {"item_id": int | None, "package_item_id": int | None,
             "unit_price": int, "quantity": int, "notes": str | None}
        payment: objek Payment / subclass-nya (punya .method)
        Return: order_id. Semua insert dalam 1 transaksi (gagal satu = batal semua).
        """
        if not cart_items:
            raise ValueError("Keranjang kosong.")
        for i in cart_items:
            if (i.get("item_id") is None) == (i.get("package_item_id") is None):
                raise ValueError("Tiap item harus punya salah satu: item_id atau package_item_id.")
            if i["quantity"] <= 0:
                raise ValueError("Quantity harus lebih dari 0.")

        sub_total = sum(i["unit_price"] * i["quantity"] for i in cart_items)
        tax = calc_tax(sub_total)
        total = sub_total + tax + delivery_fee   # report: total = sub_total + tax + delivery_fee
        pay_amount = total                       # report: payment.amount == Orders.total

        with self.conn:  # commit kalau sukses, rollback kalau error
            with self.conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO Orders (customer_id, sub_total, tax, total)
                       VALUES (%s, %s, %s, %s) RETURNING order_id""",
                    (customer_id, sub_total, tax, total),
                )
                order_id = cur.fetchone()[0]

                for i in cart_items:
                    cur.execute(
                        """INSERT INTO Order_Details
                           (order_id, item_id, package_item_id, unit_price, quantity, notes)
                           VALUES (%s, %s, %s, %s, %s, %s)""",
                        (order_id, i.get("item_id"), i.get("package_item_id"),
                         i["unit_price"], i["quantity"], i.get("notes")),
                    )

                cur.execute(
                    "INSERT INTO payment (order_id, amount, method) VALUES (%s, %s, %s)",
                    (order_id, pay_amount, payment.method),
                )
                cur.execute(
                    """INSERT INTO Delivery (order_id, courier_id, address_id, delivery_fee)
                       VALUES (%s, %s, %s, %s)""",
                    (order_id, courier_id, address_id, delivery_fee),
                )
        return order_id

    # ---------- READ (dipakai OrderStatusFrame & staff) ----------
    _ORDER_SELECT = """
        SELECT o.order_id, o.customer_id, o.staff_id, o.sub_total, o.tax, o.total,
               o.status, o.order_time,
               p.method, p.payment_status, p.amount,
               d.delivery_fee, d.courier_id, d.address_id
        FROM Orders o
        LEFT JOIN payment p  ON p.order_id = o.order_id
        LEFT JOIN Delivery d ON d.order_id = o.order_id
    """
    _COLS = ("order_id", "customer_id", "staff_id", "sub_total", "tax", "total",
             "status", "order_time", "method", "payment_status", "amount",
             "delivery_fee", "courier_id", "address_id")

    def _rows_to_dicts(self, rows):
        return [dict(zip(self._COLS, r)) for r in rows]

    def get_by_id(self, order_id):
        with self.conn.cursor() as cur:
            cur.execute(self._ORDER_SELECT + " WHERE o.order_id = %s", (order_id,))
            rows = cur.fetchall()
        result = self._rows_to_dicts(rows)
        return result[0] if result else None

    def get_by_customer(self, customer_id):
        with self.conn.cursor() as cur:
            cur.execute(
                self._ORDER_SELECT + " WHERE o.customer_id = %s ORDER BY o.order_time DESC",
                (customer_id,),
            )
            rows = cur.fetchall()
        return self._rows_to_dicts(rows)

    def get_all(self):
        """Buat staff (nomor 4)."""
        with self.conn.cursor() as cur:
            cur.execute(self._ORDER_SELECT + " ORDER BY o.order_time DESC")
            rows = cur.fetchall()
        return self._rows_to_dicts(rows)

    def get_details(self, order_id):
        """Isi pesanan (menu / paket) beserta namanya."""
        with self.conn.cursor() as cur:
            cur.execute(
                """SELECT od.order_details_id,
                          COALESCE(m.name, pk.package_name) AS item_name,
                          od.unit_price, od.quantity, od.notes
                   FROM Order_Details od
                   LEFT JOIN Menu_Item m     ON m.item_id = od.item_id
                   LEFT JOIN Package_Item pk ON pk.package_item_id = od.package_item_id
                   WHERE od.order_id = %s ORDER BY od.order_details_id""",
                (order_id,),
            )
            rows = cur.fetchall()
        cols = ("order_details_id", "item_name", "unit_price", "quantity", "notes")
        return [dict(zip(cols, r)) for r in rows]

    # ---------- UPDATE / CANCEL / DELETE (buat nomor 4 juga) ----------
    def update_status(self, order_id, new_status, staff_id=None):
        if new_status not in self.STATUSES:
            raise ValueError(f"Status tidak valid: {new_status}")
        with self.conn:
            with self.conn.cursor() as cur:
                cur.execute(
                    """UPDATE Orders
                       SET status = %s, staff_id = COALESCE(%s, staff_id)
                       WHERE order_id = %s""",
                    (new_status, staff_id, order_id),
                )
                return cur.rowcount > 0

    def cancel_order(self, order_id):
        """Hanya bisa dibatalkan kalau masih 'pending'."""
        with self.conn:
            with self.conn.cursor() as cur:
                cur.execute(
                    "UPDATE Orders SET status = 'cancelled' WHERE order_id = %s AND status = 'pending'",
                    (order_id,),
                )
                if cur.rowcount == 0:
                    raise ValueError("Pesanan tidak ditemukan atau sudah diproses, tidak bisa dibatalkan.")
                cur.execute(
                    "UPDATE payment SET payment_status = 'cancelled' WHERE order_id = %s",
                    (order_id,),
                )
        return True

    def delete_order(self, order_id):
        """Hapus permanen: anak-anaknya dulu baru Orders."""
        with self.conn:
            with self.conn.cursor() as cur:
                cur.execute("DELETE FROM Delivery WHERE order_id = %s", (order_id,))
                cur.execute("DELETE FROM payment WHERE order_id = %s", (order_id,))
                cur.execute("DELETE FROM Order_Details WHERE order_id = %s", (order_id,))
                cur.execute("DELETE FROM Orders WHERE order_id = %s", (order_id,))
                return cur.rowcount > 0
