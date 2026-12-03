"""Run ONLY the menu/cart screen on its own (without Person 1's login) to test it.

    pip install psycopg2-binary
    python demo_menu.py            # customer view
    python demo_menu.py staff      # staff view (shows the 'Manage Menu' button)

DB settings come from environment variables (defaults below)."""
import os
import sys
import tkinter as tk
from tkinter import messagebox
from types import SimpleNamespace

import psycopg2

from menu_frame import MenuFrame

try:
    conn = psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "restaurant"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD", "postgres"),
    )
except psycopg2.Error as e:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror("Database Connection Error", f"Could not connect to PostgreSQL:\n{e}")
    sys.exit(1)

user_type = "staff" if len(sys.argv) > 1 and sys.argv[1] == "staff" else "customer"
app = SimpleNamespace(db=conn, current_user=SimpleNamespace(user_type=user_type), cart=None)

root = tk.Tk()
root.title("Menu demo")
root.geometry("1000x600")
MenuFrame(root, app).pack(fill="both", expand=True)
root.mainloop()