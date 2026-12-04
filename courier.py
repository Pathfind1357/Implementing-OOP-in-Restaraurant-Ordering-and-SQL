


# ======================================================================
# courier.py
# ======================================================================

class Courier:
    def __init__(self, contact, delivery_options=None, id_courier=None):
        self.id_courier = id_courier
        self.contact = contact
        self.delivery_options = delivery_options


# ======================================================================
# courier_repository.py
# ======================================================================

class CourierRepository:
    def __init__(self, conn):
        self.conn = conn

    @staticmethod
    def _to_courier(row):
        id_courier, contact, delivery_options = row
        return Courier(contact, delivery_options, id_courier)

    # CREATE
    def create(self, courier):
        with self.conn:
            with self.conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO courier (contact, delivery_options)
                       VALUES (%s, %s) RETURNING id_courier""",
                    (courier.contact, courier.delivery_options),
                )
                courier.id_courier = cur.fetchone()[0]
        return courier

    # READ
    def get_by_id(self, id_courier):
        with self.conn.cursor() as cur:
            cur.execute(
                """SELECT id_courier, contact, delivery_options
                   FROM courier WHERE id_courier = %s""",
                (id_courier,),
            )
            row = cur.fetchone()
        return self._to_courier(row) if row else None

    def get_all(self):
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT id_courier, contact, delivery_options FROM courier ORDER BY id_courier"
            )
            rows = cur.fetchall()
        return [self._to_courier(r) for r in rows]

    # UPDATE
    def update(self, courier):
        with self.conn:
            with self.conn.cursor() as cur:
                cur.execute(
                    """UPDATE courier SET contact = %s, delivery_options = %s
                       WHERE id_courier = %s""",
                    (courier.contact, courier.delivery_options, courier.id_courier),
                )
                return cur.rowcount > 0

    # DELETE
    def delete(self, id_courier):
        """Gagal kalau kurir sudah pernah dipakai di Delivery (foreign key)."""
        try:
            with self.conn:
                with self.conn.cursor() as cur:
                    cur.execute("DELETE FROM courier WHERE id_courier = %s", (id_courier,))
                    return cur.rowcount > 0
        except Exception as e:
            if getattr(e, "pgcode", None) == "23503":
                raise ValueError("Kurir tidak bisa dihapus karena sudah dipakai di pesanan.")
            raise
