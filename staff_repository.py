from user import hash_password


class StaffRepository:
    def __init__(self, conn):
        self.conn = conn

    # --- Order Management ---
    def get_all_orders(self):
        sql = """
            SELECT o.order_id, u.name, o.sub_total, o.tax, o.total, o.status, o.order_time
            FROM Orders o
            JOIN "User" u ON o.customer_id = u.user_id
            ORDER BY o.order_id DESC
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql)
                return cur.fetchall()
        except Exception:
            self.conn.rollback()
            raise

    def update_order_status(self, order_id, status, staff_id=None):
        sql = "UPDATE Orders SET status = %s, staff_id = COALESCE(%s, staff_id) WHERE order_id = %s"
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql, (status, staff_id, order_id))
                if cur.rowcount == 0:
                    raise LookupError(f"Order {order_id} no longer exists.")
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def delete_order(self, order_id):
        queries = [
            "DELETE FROM Delivery WHERE order_id = %s",
            "DELETE FROM payment WHERE order_id = %s",
            "DELETE FROM Order_Details WHERE order_id = %s",
            "DELETE FROM Orders WHERE order_id = %s",
        ]
        try:
            with self.conn.cursor() as cur:
                for q in queries[:-1]:
                    cur.execute(q, (order_id,))
                cur.execute(queries[-1], (order_id,))
                if cur.rowcount == 0:
                    raise LookupError(f"Order {order_id} no longer exists.")
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    # --- Courier CRUD ---
    def get_all_couriers(self):
        try:
            with self.conn.cursor() as cur:
                cur.execute("SELECT id_courier, contact, delivery_options FROM Courier ORDER BY id_courier")
                return cur.fetchall()
        except Exception:
            self.conn.rollback()
            raise

    def add_courier(self, contact, delivery_options):
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO Courier (contact, delivery_options) VALUES (%s, %s)",
                    (contact, delivery_options),
                )
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def update_courier(self, id_courier, contact, delivery_options):
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    "UPDATE Courier SET contact = %s, delivery_options = %s WHERE id_courier = %s",
                    (contact, delivery_options, id_courier),
                )
                if cur.rowcount == 0:
                    raise LookupError(f"Courier {id_courier} no longer exists.")
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def delete_courier(self, id_courier):
        try:
            with self.conn.cursor() as cur:
                cur.execute("DELETE FROM Courier WHERE id_courier = %s", (id_courier,))
                if cur.rowcount == 0:
                    raise LookupError(f"Courier {id_courier} no longer exists.")
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    # --- Staff Account CRUD ---
    def get_all_staff(self):
        sql = """
            SELECT user_id, name, username, role
            FROM "User"
            WHERE user_type = 'staff'
            ORDER BY user_id
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql)
                return cur.fetchall()
        except Exception:
            self.conn.rollback()
            raise

    def add_staff(self, name, username, password_hash, role):
        sql = """
            INSERT INTO "User" (name, username, password_hash, role, user_type)
            VALUES (%s, %s, %s, %s, 'staff')
        """
        hashed = hash_password(password_hash)
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql, (name, username, hashed, role))
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def update_staff(self, user_id, name, username, role, password_hash=None):
        try:
            with self.conn.cursor() as cur:
                if password_hash:
                    hashed = hash_password(password_hash)
                    cur.execute(
                        """UPDATE "User" SET name=%s, username=%s, role=%s, password_hash=%s
                           WHERE user_id=%s AND user_type='staff'""",
                        (name, username, role, hashed, user_id),
                    )
                else:
                    cur.execute(
                        """UPDATE "User" SET name=%s, username=%s, role=%s
                           WHERE user_id=%s AND user_type='staff'""",
                        (name, username, role, user_id),
                    )
                if cur.rowcount == 0:
                    raise LookupError(f"Staff account {user_id} no longer exists.")
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def delete_staff(self, user_id):
        try:
            with self.conn.cursor() as cur:
                cur.execute('DELETE FROM "User" WHERE user_id = %s AND user_type = \'staff\'', (user_id,))
                if cur.rowcount == 0:
                    raise LookupError(f"Staff account {user_id} no longer exists.")
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise