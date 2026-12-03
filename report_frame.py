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
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql)
                return cur.fetchone() or (0, 0, 0, 0)
        except Exception:
            self.conn.rollback()
            raise

    def get_order_summary_by_status(self):
        sql = """
            SELECT status, COUNT(order_id), COALESCE(SUM(sub_total), 0),
                   COALESCE(SUM(tax), 0), COALESCE(SUM(total), 0)
            FROM Orders
            GROUP BY status
            ORDER BY COUNT(order_id) DESC
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql)
                return cur.fetchall()
        except Exception:
            self.conn.rollback()
            raise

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
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql)
                return cur.fetchall()
        except Exception:
            self.conn.rollback()
            raise

    def get_payment_summary(self):
        sql = """
            SELECT COALESCE(method, 'Unspecified'), payment_status,
                   COUNT(payment_id), COALESCE(SUM(amount), 0)
            FROM payment
            GROUP BY method, payment_status
            ORDER BY COALESCE(SUM(amount), 0) DESC
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql)
                return cur.fetchall()
        except Exception:
            self.conn.rollback()
            raise