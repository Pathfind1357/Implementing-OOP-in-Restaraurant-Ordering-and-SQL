


# ======================================================================
# address.py
# ======================================================================

class Address:
    def __init__(self, user_id, full_address, label=None, city=None, address_id=None):
        self.address_id = address_id
        self.user_id = user_id
        self.full_address = full_address
        self.label = label
        self.city = city

    def short(self):
        """One-line text for dropdowns, e.g. 'Home - Jl. Merdeka No. 10, Jakarta'"""
        parts = [self.full_address]
        if self.city:
            parts.append(self.city)
        text = ", ".join(parts)
        return f"{self.label} - {text}" if self.label else text

# ======================================================================
# address_repository.py
# ======================================================================

class AddressRepository:
    def __init__(self, conn):
        self.conn = conn  # koneksi psycopg2 dari class Database (nomor 1)

    @staticmethod
    def _to_address(row):
        address_id, user_id, full_address, label, city = row
        return Address(user_id, full_address, label, city, address_id)

    # CREATE
    def create(self, address):
        with self.conn:
            with self.conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO address (user_id, full_address, label, city)
                       VALUES (%s, %s, %s, %s) RETURNING address_id""",
                    (address.user_id, address.full_address, address.label, address.city),
                )
                address.address_id = cur.fetchone()[0]
        return address

    # READ
    def get_by_id(self, address_id):
        with self.conn.cursor() as cur:
            cur.execute(
                """SELECT address_id, user_id, full_address, label, city
                   FROM address WHERE address_id = %s""",
                (address_id,),
            )
            row = cur.fetchone()
        return self._to_address(row) if row else None

    def get_by_user(self, user_id):
        with self.conn.cursor() as cur:
            cur.execute(
                """SELECT address_id, user_id, full_address, label, city
                   FROM address WHERE user_id = %s ORDER BY address_id""",
                (user_id,),
            )
            rows = cur.fetchall()
        return [self._to_address(r) for r in rows]

    # UPDATE
    def update(self, address):
        with self.conn:
            with self.conn.cursor() as cur:
                cur.execute(
                    """UPDATE address
                       SET full_address = %s, label = %s, city = %s
                       WHERE address_id = %s""",
                    (address.full_address, address.label, address.city, address.address_id),
                )
                return cur.rowcount > 0

    # DELETE
    def delete(self, address_id):
        """Gagal kalau alamat sudah dipakai di Delivery (foreign key)."""
        try:
            with self.conn:
                with self.conn.cursor() as cur:
                    cur.execute("DELETE FROM address WHERE address_id = %s", (address_id,))
                    return cur.rowcount > 0
        except Exception as e:
            if getattr(e, "pgcode", None) == "23503":  # foreign_key_violation
                raise ValueError("Alamat tidak bisa dihapus karena sudah dipakai di pesanan.")
            raise
