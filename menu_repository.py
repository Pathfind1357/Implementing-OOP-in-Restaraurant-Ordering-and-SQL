"""MenuRepository: all SQL for Menu_Item, Package_Item and Includes.

`db` can be any of: a psycopg2 connection, or your Database class exposing
.conn / .connection / .get_connection(). If your Database class is different,
only _connection() below needs to change."""
from contextlib import contextmanager

import psycopg2
from psycopg2 import errors as pg_errors

from menu_item import MenuItem
from package_item import PackageItem


class RepositoryError(Exception):
    pass


_ITEM_COLS = "item_id, name, price, description, image, category, is_available, is_fav_food"


class MenuRepository:
    def __init__(self, db):
        self.db = db

    # ------------------------------------------------------------ plumbing
    def _connection(self):
        d = self.db
        if hasattr(d, "cursor") and hasattr(d, "commit"):
            return d
        for name in ("conn", "connection", "get_connection"):
            c = getattr(d, name, None)
            if c is None:
                continue
            if not (hasattr(c, "cursor") and hasattr(c, "commit")) and callable(c):
                c = c()
            if hasattr(c, "cursor"):
                return c
        raise RepositoryError("MenuRepository: cannot find a database connection on db.")

    @contextmanager
    def _tx(self):
        conn = self._connection()
        try:
            with conn.cursor() as cur:
                yield cur
            conn.commit()
        except RepositoryError:
            conn.rollback()
            raise
        except pg_errors.ForeignKeyViolation:
            conn.rollback()
            raise RepositoryError(
                "This record is already used in orders, so it can't be deleted. "
                "Mark it as unavailable instead.")
        except psycopg2.Error as e:
            conn.rollback()
            raise RepositoryError(str(e).strip())

    @staticmethod
    def _to_item(r):
        return MenuItem(id=r[0], name=r[1], price=r[2], description=r[3], image=r[4],
                        category=r[5], is_available=r[6], is_fav_food=r[7])

    # ------------------------------------------------------------ Menu_Item
    def get_menu_items(self, only_available=False, category=None, search=None):
        where, params = [], []
        if only_available:
            where.append("is_available = true")
        if category:
            where.append("category = %s")
            params.append(category)
        if search:
            where.append("(name ILIKE %s OR description ILIKE %s)")
            params += [f"%{search}%"] * 2
        sql = f"SELECT {_ITEM_COLS} FROM Menu_Item"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY category NULLS LAST, name"
        with self._tx() as cur:
            cur.execute(sql, params)
            return [self._to_item(r) for r in cur.fetchall()]

    def get_menu_item(self, item_id):
        with self._tx() as cur:
            cur.execute(f"SELECT {_ITEM_COLS} FROM Menu_Item WHERE item_id = %s", (item_id,))
            r = cur.fetchone()
            return self._to_item(r) if r else None

    def get_categories(self):
        with self._tx() as cur:
            cur.execute("SELECT DISTINCT category FROM Menu_Item "
                        "WHERE category IS NOT NULL ORDER BY category")
            return [r[0] for r in cur.fetchall()]

    def create_menu_item(self, item: MenuItem) -> int:
        with self._tx() as cur:
            cur.execute(
                "INSERT INTO Menu_Item (name, price, description, image, category, "
                "is_available, is_fav_food) VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING item_id",
                (item.name, item.price, item.description, item.image, item.category,
                 item.is_available, item.is_fav_food))
            item.id = cur.fetchone()[0]
        return item.id

    def update_menu_item(self, item: MenuItem):
        with self._tx() as cur:
            cur.execute(
                "UPDATE Menu_Item SET name=%s, price=%s, description=%s, image=%s, "
                "category=%s, is_available=%s, is_fav_food=%s WHERE item_id=%s",
                (item.name, item.price, item.description, item.image, item.category,
                 item.is_available, item.is_fav_food, item.id))
            if cur.rowcount == 0:
                raise RepositoryError("Menu item not found.")

    def delete_menu_item(self, item_id):
        with self._tx() as cur:
            cur.execute("DELETE FROM Includes WHERE item_id = %s", (item_id,))
            cur.execute("DELETE FROM Menu_Item WHERE item_id = %s", (item_id,))

    # ------------------------------------------------------------ Package_Item
    def get_packages(self, only_available=False):
        sql = ("SELECT package_item_id, package_name, package_price, package_description, "
               "package_available FROM Package_Item")
        if only_available:
            sql += " WHERE package_available = true"
        sql += " ORDER BY package_name"
        with self._tx() as cur:
            cur.execute(sql)
            packages = [PackageItem(id=r[0], name=r[1], price=r[2], description=r[3],
                                    is_available=r[4]) for r in cur.fetchall()]
            by_id = {p.id: p for p in packages}
            if by_id:
                cur.execute(
                    "SELECT inc.package_item_id, m.item_id, m.name, m.price, m.description, "
                    "m.image, m.category, m.is_available, m.is_fav_food "
                    "FROM Includes inc JOIN Menu_Item m ON m.item_id = inc.item_id "
                    "WHERE inc.package_item_id = ANY(%s) ORDER BY m.name",
                    (list(by_id),))
                for r in cur.fetchall():
                    by_id[r[0]].items.append(self._to_item(r[1:]))
            return packages

    def create_package(self, pkg: PackageItem, item_ids) -> int:
        with self._tx() as cur:
            cur.execute(
                "INSERT INTO Package_Item (package_name, package_price, package_description, "
                "package_available) VALUES (%s,%s,%s,%s) RETURNING package_item_id",
                (pkg.name, pkg.price, pkg.description, pkg.is_available))
            pkg.id = cur.fetchone()[0]
            self._set_includes(cur, pkg.id, item_ids)
        return pkg.id

    def update_package(self, pkg: PackageItem, item_ids):
        with self._tx() as cur:
            cur.execute(
                "UPDATE Package_Item SET package_name=%s, package_price=%s, "
                "package_description=%s, package_available=%s WHERE package_item_id=%s",
                (pkg.name, pkg.price, pkg.description, pkg.is_available, pkg.id))
            if cur.rowcount == 0:
                raise RepositoryError("Package not found.")
            cur.execute("DELETE FROM Includes WHERE package_item_id = %s", (pkg.id,))
            self._set_includes(cur, pkg.id, item_ids)

    def delete_package(self, package_id):
        with self._tx() as cur:
            cur.execute("DELETE FROM Includes WHERE package_item_id = %s", (package_id,))
            cur.execute("DELETE FROM Package_Item WHERE package_item_id = %s", (package_id,))

    @staticmethod
    def _set_includes(cur, package_id, item_ids):
        for item_id in dict.fromkeys(item_ids):      # de-duplicate, keep order
            cur.execute("INSERT INTO Includes (package_item_id, item_id) VALUES (%s,%s)",
                        (package_id, item_id))
