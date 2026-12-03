from tkinter import Tk, messagebox
import psycopg2

from app import App
from database import Database

def main():
    db = Database()
    try:
        db.connect()
    except psycopg2.OperationalError as err:
        messagebox.showerror("Database Connection Error", f"Tidak dapat terhubung ke database: {err}")
        return

    app = App(db)
    # 2     = from menu_frame import MenuFrame -> app.add_screen("menu", MenuFrame)
    # 3     = app.add_screen("address", AddressFrame)
    #         app.add_screen("checkout", CheckoutFrame)
    #         app.add_screen("order_status", OrderStatusFrame)
    # 4     = app.add_screen("staff_home", StaffHomeFrame)

    app.show("login")
    app.run()
    db.close()

    if __name__ == "__main__":
        main()