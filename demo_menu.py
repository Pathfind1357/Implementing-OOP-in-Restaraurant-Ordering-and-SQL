import os
import sys
import tkinter as tk
from types import SimpleNamespace

import psycopg2

from menu_frame import MenuFrame

conn = psycopg2.connect(
    host=os.getenv("PGHOST", "localhost"),
    port=os.getenv("PGPORT", "5432"),
    dbname=os.getenv("PGDATABASE", "restaurant"),
    user=os.getenv("PGUSER", "postgres"),
    password=os.getenv("PGPASSWORD", "postgres"),
)

user_type = "staff" if len(sys.argv) > 1 and sys.argv[1] == "staff" else "customer"
app = SimpleNamespace(db=conn, current_user=SimpleNamespace(user_type=user_type), cart=None)

root = tk.Tk()
root.title("Menu demo")
root.geometry("1000x600")
MenuFrame(root, app).pack(fill="both", expand=True)
root.mainloop()
