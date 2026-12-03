import tkinter as tk
from tkinter import Tk, messagebox

import psycopg2

from address import AddressRepository
from app import App
from cart import Cart
from courier import CourierRepository
from database import Database
from order import OrderRepository
from staff import ReportRepository, StaffRepository
from ui_menu import MenuFrame
from ui_order import AddressFrame, CheckoutFrame, OrderStatusFrame
from ui_staff import (CourierManageFrame, OrderManageFrame, ReportFrame,
                      StaffHomeFrame, StaffManageFrame)


def register_screens(app):
    """Plug every screen into the App. app.show(name) builds the screen via the function given here.

    Each entry is a function (parent, app, **options) -> frame, so a screen keeps its own
    constructor and only this file knows how the repositories and callbacks are connected.
    """
    conn = lambda: app.db.connection           # repositories get the raw psycopg2 connection
    user_id = lambda: app.current_user.user_id

    # ---- P2: menu (MenuFrame already takes (parent, app))
    app.add_screen("menu", MenuFrame)

    # ---- P3: customer side
    def address_screen(parent, app, **options):
        options.setdefault("on_select", lambda address: app.show("checkout"))
        return AddressFrame(parent, AddressRepository(conn()), user_id(), **options)

    def cart_lines():
        # Cart lines plus the item name, which CheckoutFrame shows in its table
        return [dict(ci.to_order_line(), name=ci.orderable.name) for ci in app.cart.items]

    def order_placed(order_id):
        app.cart.clear()
        app.show("order_status")

    def checkout_screen(parent, app, **options):
        if app.cart is None:
            app.cart = Cart()
        return CheckoutFrame(parent, OrderRepository(conn()), AddressRepository(conn()),
                             CourierRepository(conn()), user_id(),
                             get_cart_items=cart_lines,
                             on_order_placed=order_placed,
                             on_manage_address=lambda: app.show("address"))

    def order_status_screen(parent, app, **options):
        return OrderStatusFrame(parent, OrderRepository(conn()), user_id())

    app.add_screen("address", address_screen)
    app.add_screen("checkout", checkout_screen)
    app.add_screen("order_status", order_status_screen)

    # ---- P4: staff side (each screen checks the logged-in staff member's role)
    def open_staff_screen(name):                # StaffHomeFrame buttons: orders / menu / couriers / staff / report
        app.show("menu" if name == "menu" else f"staff_{name}")

    def back_home():
        app.show("staff_home")

    def guarded(permission, build):
        """Show the screen only if the logged-in user is staff whose role has `permission`."""
        def screen(parent, app, **options):
            user = app.current_user
            if not hasattr(user, "can") or not user.can(permission):
                frame = tk.Frame(parent)
                tk.Label(frame, text="You do not have access to this screen.").pack(pady=60)
                return frame
            return build(parent, app, **options)
        return screen

    app.add_screen("staff_home", guarded("view_orders", lambda parent, app, **o: StaffHomeFrame(
        parent, navigate=open_staff_screen, on_logout=app.logout, staff=app.current_user)))
    app.add_screen("staff_orders", guarded("view_orders", lambda parent, app, **o: OrderManageFrame(
        parent, StaffRepository(conn()), on_back=back_home, staff=app.current_user)))
    app.add_screen("staff_couriers", guarded("manage_couriers", lambda parent, app, **o: CourierManageFrame(
        parent, StaffRepository(conn()), on_back=back_home)))
    app.add_screen("staff_staff", guarded("manage_staff", lambda parent, app, **o: StaffManageFrame(
        parent, StaffRepository(conn()), on_back=back_home)))
    app.add_screen("staff_report", guarded("view_report", lambda parent, app, **o: ReportFrame(
        parent, ReportRepository(conn()), on_back=back_home)))


def main():
    db = Database()
    try:
        db.connect()
    except psycopg2.OperationalError as err:
        root = Tk()
        root.withdraw()
        messagebox.showerror("Database Connection Error", f"Tidak dapat terhubung ke database: {err}")
        root.destroy()
        return

    app = App(db)
    register_screens(app)
    app.show("login")
    app.run()
    db.close()


if __name__ == "__main__":
    main()
