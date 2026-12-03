import re


STAFF_ROLES = ("staff", "manager", "kurir")


def _require_non_empty(**fields):
    missing = [
        name for name, value in fields.items()
        if value is None or not value.strip()
    ]
    if missing:
        raise ValueError(f"Please fill in: {', '.join(missing)}.")


def _validate_staff_fields(name, username, role, password=None, require_password=False):
    fields = {"Name": name, "Username": username, "Role": role}
    if require_password or password:
        fields["Password"] = password
    _require_non_empty(**fields)

    if not any(char.isalpha() for char in name) or not all(
        char.isalpha() or char in " '-" for char in name
    ):
        raise ValueError("Name may contain only letters, spaces, apostrophes, and hyphens.")
    if not re.fullmatch(r"[A-Za-z0-9_.]{3,32}", username):
        raise ValueError("Username must be 3 to 32 characters using letters, numbers, underscores, or dots.")
    if role not in STAFF_ROLES:
        raise ValueError(f"Role must be one of: {', '.join(STAFF_ROLES)}.")
    if require_password and len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")
    if password and len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")


class StaffRepository:
    def __init__(self, conn):
        self.conn = conn

    # --- Orders ---
    def get_all_orders(self):
        sql = """
            SELECT o.order_id, u.name, o.total, o.status, o.order_time
            FROM Orders o JOIN "User" u ON o.customer_id = u.user_id
            ORDER BY o.order_id DESC
        """
        with self.conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()

    def update_order_status(self, order_id, new_status):
        with self.conn.cursor() as cur:
            cur.execute("UPDATE Orders SET status = %s WHERE order_id = %s", (new_status, order_id))
        self.conn.commit()

    def delete_order(self, order_id):
        with self.conn.cursor() as cur:
            for tbl in ("Delivery", "payment", "Order_Details", "Orders"):
                cur.execute(f"DELETE FROM {tbl} WHERE order_id = %s", (order_id,))
        self.conn.commit()

    # --- Couriers ---
    def get_all_couriers(self):
        with self.conn.cursor() as cur:
            cur.execute("SELECT id_courier, contact, delivery_options FROM Courier ORDER BY id_courier")
            return cur.fetchall()

    def add_courier(self, contact, options):
        _require_non_empty(Contact=contact, **{"Delivery options": options})
        contact = contact.strip()
        options = options.strip()
        with self.conn.cursor() as cur:
            cur.execute("INSERT INTO Courier (contact, delivery_options) VALUES (%s, %s)", (contact, options))
        self.conn.commit()

    def update_courier(self, cid, contact, options):
        _require_non_empty(Contact=contact, **{"Delivery options": options})
        contact = contact.strip()
        options = options.strip()
        with self.conn.cursor() as cur:
            cur.execute("UPDATE Courier SET contact=%s, delivery_options=%s WHERE id_courier=%s", (contact, options, cid))
        self.conn.commit()

    def delete_courier(self, cid):
        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM Courier WHERE id_courier=%s", (cid,))
        self.conn.commit()

    # --- Staff Accounts ---
    def get_all_staff(self):
        with self.conn.cursor() as cur:
            cur.execute('SELECT user_id, name, username, role FROM "User" WHERE user_type=\'staff\' ORDER BY user_id')
            return cur.fetchall()

    def add_staff(self, name, username, password, role):
        _require_non_empty(Name=name, Username=username, Password=password, Role=role)
        name, username, role = name.strip(), username.strip(), role.strip()
        _validate_staff_fields(name, username, role, password, require_password=True)
        sql = 'INSERT INTO "User" (name, username, password_hash, role, user_type) VALUES (%s, %s, %s, %s, \'staff\')'
        with self.conn.cursor() as cur:
            cur.execute(sql, (name, username, password, role))
        self.conn.commit()

    def update_staff(self, uid, name, username, role, password=None):
        _require_non_empty(Name=name, Username=username, Role=role)
        name, username, role = name.strip(), username.strip(), role.strip()
        if password is not None and not password.strip():
            password = None
        _validate_staff_fields(name, username, role, password)
        with self.conn.cursor() as cur:
            if password:
                cur.execute('UPDATE "User" SET name=%s, username=%s, role=%s, password_hash=%s WHERE user_id=%s',
                            (name, username, role, password, uid))
            else:
                cur.execute('UPDATE "User" SET name=%s, username=%s, role=%s WHERE user_id=%s',
                            (name, username, role, uid))
        self.conn.commit()

    def delete_staff(self, uid):
        with self.conn.cursor() as cur:
            cur.execute('DELETE FROM "User" WHERE user_id=%s AND user_type=\'staff\'', (uid,))
        self.conn.commit()


class ReportRepository:
    def __init__(self, conn):
        self.conn = conn

    def get_overall_summary(self):
        sql = """
            SELECT
                COUNT(order_id),
                COALESCE(SUM(CASE WHEN LOWER(status) != 'cancelled' THEN total ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN LOWER(status) != 'cancelled' THEN tax ELSE 0 END), 0)
            FROM Orders
        """
        with self.conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchone()

    def get_orders_by_status(self):
        sql = "SELECT status, COUNT(order_id), COALESCE(SUM(total), 0) FROM Orders GROUP BY status ORDER BY COUNT(order_id) DESC"
        with self.conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()

    def get_top_menu_items(self):
        sql = """
            SELECT m.name, SUM(od.quantity) AS qty, SUM(od.unit_price * od.quantity) AS sales
            FROM Order_Details od
            JOIN Menu_Item m ON od.item_id = m.item_id
            JOIN Orders o ON od.order_id = o.order_id
            WHERE LOWER(o.status) != 'cancelled'
            GROUP BY m.item_id, m.name
            ORDER BY qty DESC
        """
        with self.conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()