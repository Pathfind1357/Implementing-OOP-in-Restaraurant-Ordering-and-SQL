import tkinter as tk
import psycopg2

from report_repository import ReportRepository
from report_frame import ReportFrame
from staff_repository import StaffRepository
from staff_frames import (
    StaffHomeFrame,
    OrderManageFrame,
    CourierManageFrame,
    StaffManageFrame,
)


def main():
    conn = psycopg2.connect(
        host="localhost",
        port=5432,
        dbname="restaurant",  # update to your DB name
        user="postgres",
        password="password",  # update to your PostgreSQL password
    )

    staff_repo = StaffRepository(conn)
    report_repo = ReportRepository(conn)

    root = tk.Tk()
    root.title("Restaurant Ordering - Staff Portal")
    root.geometry("820x500")

    current_frame = [None]

    def show_frame(screen):
        if current_frame[0] is not None:
            current_frame[0].destroy()

        if screen == "home":
            frame = StaffHomeFrame(root, navigate=show_frame, on_logout=root.destroy)
        elif screen == "orders":
            frame = OrderManageFrame(root, staff_repo, on_back=lambda: show_frame("home"))
        elif screen == "couriers":
            frame = CourierManageFrame(root, staff_repo, on_back=lambda: show_frame("home"))
        elif screen == "staff":
            frame = StaffManageFrame(root, staff_repo, on_back=lambda: show_frame("home"))
        elif screen == "report":
            frame = ReportFrame(root, report_repo, on_back=lambda: show_frame("home"))

        frame.pack(fill="both", expand=True)
        current_frame[0] = frame

    show_frame("home")
    root.mainloop()
    conn.close()


if __name__ == "__main__":
    main()