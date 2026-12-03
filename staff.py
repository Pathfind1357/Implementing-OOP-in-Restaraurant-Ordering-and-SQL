


from order import ORDER_STATUSES
from user import STAFF_ROLES, hash_password


def _check_role(role):
    role = (role or "").strip().lower()
    if role not in STAFF_ROLES:
        raise ValueError("Role must be one of: " + ", ".join(STAFF_ROLES) + ".")
    return role


# ======================================================================
# staff_repository.py
# ======================================================================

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
        with self.conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()

    def update_order_status(self, order_id, status, staff_id=None):
        if status not in ORDER_STATUSES:
            raise ValueError(f"Invalid status: {status}")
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
        with self.conn.cursor() as cur:
            cur.execute("SELECT id_courier, contact, delivery_options FROM Courier ORDER BY id_courier")
            return cur.fetchall()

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
        with self.conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()

    def add_staff(self, name, username, password, role):
        role = _check_role(role)
        if not password:
            raise ValueError("Password is required.")
        sql = """
            INSERT INTO "User" (name, username, password_hash, role, user_type)
            VALUES (%s, %s, %s, %s, 'staff')
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql, (name, username, hash_password(password), role))
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def update_staff(self, user_id, name, username, role, password=None):
        role = _check_role(role)
        try:
            with self.conn.cursor() as cur:
                if password:
                    cur.execute(
                        """UPDATE "User" SET name=%s, username=%s, role=%s, password_hash=%s
                           WHERE user_id=%s AND user_type='staff'""",
                        (name, username, role, hash_password(password), user_id),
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
                cur.execute("DELETE FROM \"User\" WHERE user_id = %s AND user_type = 'staff'", (user_id,))
                if cur.rowcount == 0:
                    raise LookupError(f"Staff account {user_id} no longer exists.")
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise


# ======================================================================
# report_repository.py
# ======================================================================

class ReportRepository:
    def __init__(self, conn):
        self.conn = conn

    def get_overall_summary(self):
        sql = """
            SELECT
                COUNT(order_id),
                COALESCE(SUM(CASE WHEN LOWER(status) != 'cancelled' THEN total ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN LOWER(status) != 'cancelled' THEN tax ELSE 0 END), 0),
                COALESCE(AVG(CASE WHEN LOWER(status) != 'cancelled' THEN total END), 0)
            FROM Orders
        """
        with self.conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchone() or (0, 0, 0, 0)

    def get_order_summary_by_status(self): 
        sql = """
            SELECT status, COUNT(order_id), COALESCE(SUM(sub_total), 0),
                   COALESCE(SUM(tax), 0), COALESCE(SUM(total), 0)
            FROM Orders
            GROUP BY status
            ORDER BY COUNT(order_id) DESC
        """
        with self.conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()

    def get_top_selling_items(self):
        sql = """
            SELECT
                COALESCE(m.name, p.package_name) AS item_name,
                CASE WHEN od.item_id IS NOT NULL THEN COALESCE(m.category, 'Menu') ELSE 'Package' END AS item_type,
                SUM(od.quantity) AS qty_sold,
                SUM(od.unit_price * od.quantity) AS total_sales
            FROM Order_Details od
            JOIN Orders o ON od.order_id = o.order_id
            LEFT JOIN Menu_Item m ON od.item_id = m.item_id
            LEFT JOIN Package_Item p ON od.package_item_id = p.package_item_id
            WHERE LOWER(o.status) != 'cancelled'
            GROUP BY item_name, item_type
            ORDER BY qty_sold DESC
        """
        with self.conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()

    def get_payment_summary(self):
        sql = """
            SELECT COALESCE(method, 'Unspecified'), payment_status,
                   COUNT(payment_id), COALESCE(SUM(amount), 0)
            FROM payment
            GROUP BY method, payment_status
            ORDER BY COALESCE(SUM(amount), 0) DESC
        """
        with self.conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()
