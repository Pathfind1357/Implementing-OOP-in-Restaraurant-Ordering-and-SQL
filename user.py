"""User classes (inheritance), password hashing, and the SQL for the User table."""
import hashlib
from abc import ABC, abstractmethod

from psycopg2 import errors as pg_errors

# ---------------------------------------------------------------- password hashing
def hash_password(password):
    """SHA-256 of the password: 64 characters, fits password_hash varchar(300)."""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(password, stored):
    """Hash what the user typed and compare it with the stored hash."""
    return hash_password(password) == stored


# ---------------------------------------------------------------- staff roles (report: permission matrix FR-17)
STAFF_ROLES = ("manager", "cashier", "worker")

PERMISSIONS = {
    "manager": {"view_orders", "update_status", "cancel_order", "delete_order",
                "manage_menu", "toggle_availability", "manage_couriers", "manage_staff", "view_report"},
    "cashier": {"view_orders", "update_status", "cancel_order"},
    "worker":  {"view_orders", "update_status", "toggle_availability"},
}
WORKER_STATUSES = ("preparing",)      # a worker may only move an order to 'preparing'


# ---------------------------------------------------------------- the classes
class User(ABC):
    """Superclass: what Customer and Staff share. Abstract, so only a Customer or a Staff exists."""

    def __init__(self, user_id, name, password_hash):
        self.user_id = user_id
        self.name = name
        self.__password_hash = password_hash        # private: nothing outside reads it

    def verify_password(self, password):
        return verify_password(password, self.__password_hash)

    @abstractmethod
    def role_label(self):
        """Text shown next to the name, e.g. 'Pelanggan'."""

    @abstractmethod
    def open_home(self, app):
        """The first screen after login (polymorphism)."""


class Customer(User):
    def __init__(self, user_id, name, password_hash, phone, email):
        super().__init__(user_id, name, password_hash)
        self.phone = phone
        self.email = email

    def role_label(self):
        return "Pelanggan"

    def open_home(self, app):
        app.show("menu")                  # Person 2's screen


class Staff(User):
    def __init__(self, user_id, name, password_hash, username, role):
        super().__init__(user_id, name, password_hash)
        self.username = username
        self.role = role

    def role_label(self):
        return self.role.capitalize() if self.role else "Staf"

    def can(self, permission):
        """True if this staff member's role allows the action (see PERMISSIONS)."""
        return permission in PERMISSIONS.get(self.role, ())

    def allowed_statuses(self, statuses):
        """The order statuses this role may set (managers and cashiers: all, workers: preparing only)."""
        if self.role == "worker":
            return tuple(s for s in statuses if s in WORKER_STATUSES)
        return tuple(statuses) if self.can("update_status") else ()

    def open_home(self, app):
        app.show("staff_home")            # Person 4's screen


def user_from_row(row):
    """Turn a row of the User table into a Customer or a Staff."""
    if row["user_type"] == "customer":
        return Customer(row["user_id"], row["name"], row["password_hash"], row["phone"], row["email"])
    return Staff(row["user_id"], row["name"], row["password_hash"], row["username"], row["role"])


# ---------------------------------------------------------------- the SQL
class UserRepository:
    """All SQL for the User table. Errors are ValueError with a message the screen can show."""

    def __init__(self, db):
        self.db = db

    def create(self, name, password, user_type, phone=None, email=None, username=None, role=None):
        """Hash the password, insert the user, return the new user_id."""
        sql = """insert into "User" (name, password_hash, user_type, phone, email, username, role)
                 values (%s, %s, %s, %s, %s, %s, %s) returning user_id"""
        try:
            with self.db.transaction() as cur:
                cur.execute(sql, (name, hash_password(password), user_type, phone, email, username, role))
                return cur.fetchone()["user_id"]
        except pg_errors.UniqueViolation as err:
            if "email" in (err.diag.constraint_name or ""):
                raise ValueError("Email sudah terdaftar.") from err
            raise ValueError("Username sudah dipakai.") from err

    def find_by_login(self, identifier):
        """Email OR username, not case-sensitive. Returns a Customer/Staff or None."""
        row = self.db.fetch_one(
            'select * from "User" where lower(email) = lower(%s) or lower(username) = lower(%s) limit 1',
            (identifier, identifier))
        return user_from_row(row) if row else None

    def find_by_id(self, user_id):
        row = self.db.fetch_one('select * from "User" where user_id = %s', (user_id,))
        return user_from_row(row) if row else None

    def list_by_type(self, user_type):
        rows = self.db.fetch_all('select * from "User" where user_type = %s order by user_id', (user_type,))
        return [user_from_row(row) for row in rows]

    def update_profile(self, user_id, name, phone=None, email=None):
        try:
            self.db.execute('update "User" set name = %s, phone = %s, email = %s where user_id = %s',
                            (name, phone, email, user_id))
        except pg_errors.UniqueViolation as err:
            raise ValueError("Email sudah terdaftar.") from err

    def delete(self, user_id):
        try:
            self.db.execute('delete from "User" where user_id = %s', (user_id,))
        except pg_errors.ForeignKeyViolation as err:
            raise ValueError("Pengguna tidak bisa dihapus karena masih punya alamat atau pesanan.") from err


# ---------------------------------------------------------------- helper for testing
if __name__ == "__main__":
    # python user.py   -> gives the dummy-data users a real password ('password123') so you can log in.
    # Only touches users whose password_hash is not a 64-character SHA-256 hash.
    from database import Database

    db = Database()
    db.connect()
    rows = db.fetch_all("""select user_id from "User" where length(password_hash) <> 64""")
    for row in rows:
        db.execute('update "User" set password_hash = %s where user_id = %s',
                   (hash_password("password123"), row["user_id"]))
    db.close()
    print(f"{len(rows)} user diperbarui. Password: password123")
    print("Pelanggan: budi@mail.com, siti@mail.com, andi@mail.com | Staf: rina.kasir (cashier), doni.manager (manager), wawan.worker (worker)")