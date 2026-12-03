import re
import tkinter as tk
import traceback
from tkinter import messagebox, ttk
from turtle import width

from user import UserRepository
APP_TITLE = "Restaurant Ordering System"
PUBLIC_SCREENS = ("login", "register")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_PATTERN = re.compile(r"^(?:\+62|62|0)8[1-9][0-9]{6,10}$")

class App(tk.Tk):
    def __init__(self, db):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("960x680")
        self.minsize(820, 600)

        self.db = db
        self.users = UserRepository(db)
        self.current_user = None
        self.cart = None
        self.screens = {}

        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Title.Tlabel", font=("Segoe UI", 18, "bold"))
        style.configure("Muted.Tlabel", foreground="#666666")
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=8)
        style.configure("Topbar.TFrame", background="#2c3e50")
        style.configure("Topbar.TLabel", background="#2c3e50", foreground="white",
                        font=("Segoe UI", 10, "bold"))

        # Topbar (visible after log in)
        self.topbar = ttk.Frame(self, style="Topbar.TFrame", padding=(12, 8))
        self.topbar_label = ttk.Label(self.topbar, style="Topbar.TLabel")
        self.topbar_label.pack(side="left")
        ttk.Button(self.topbar, text="Logout", command=self.logout).pack(side="right")
        ttk.Button(self.topbar, text="Homepage", command=self.go_homepage).pack(side="right", padx=6)

        self.body = ttk.Frame(self)
        self.body.pack(fill="both", expand=True)

        # ---------------------------------------------------------------------- Navigation
        def add_screen(self, name, frame_class):
            self.screens[name] = frame_class

        def show(self, name, **options):
            if name not in PUBLIC_SCREENS and self.current_user is None:
                name, options = "login", {}
            self.clear_screen()
            if name == "login":
                self.login_screen(**options)
            elif name == "register":
                self.registration_screen()
            elif name in self.screens:
                self.screens[name](self.body, self, **options).pack(fill="both", expand=True)
            else:
                ttk.Label(self.body, text=f"Screen '{name}' not found", style="Muted.Tlabel").pack(pady=60)
            self.update_topbar()

        def clear_screen(self):
            for widget in self.body.winfo_children():
                widget.destroy()

        def go_home(self):
            self.current_user.open_home(self)

        def logout(self):
            self.current_user = None
            self.cart = None
            self.show("login")

        def update_topbar(self):
            if self.current_user is None:
                self.topbar.pack_forget()
                return
            self.topbar_label.configure(
                text=f"{self.current_user.name} ({self.current_user.role_label()})")
            if not self.topbar.winfo_ismapped():
                self.topbar.pack(side="top", fill="x", before=self.body)

        def run(self):
            self.mainloop()

        def report_callback_exception(self, exc_type, exc_value, exc_tb):
            """Any error in any button (database down, bug...) shows a popup instead of failing silently."""
            traceback.print_exception(exc_type, exc_value, exc_tb)
            messagebox.showerror("Terjadi kesalahan", str(exc_value))

        # ------------------------------------------------------------ small widget helpers
        def make_card(self, width=380):
            card = ttk.Frame(self.body, padding=28, relief="solid", borderwidth=1)
            card.place(relx=0.5, rely=0.45, anchor="center", width=width)
            return card

        @staticmethod
        def make_field(parent, label, show=""):
            ttk.Label(parent, text=label).pack(anchor="w", pady=(8, 2))
            entry = ttk.Entry(parent, show=show)
            entry.pack(fill="x")
            return entry

        # ------------------------------------------------------------ Login
        def login_screen(self, prefill=""):
            card = self.make_card()
            ttk.Label(card, text="Masuk", style="Title.TLabel").pack(anchor="w")
            ttk.Label(card, text="Login untuk mulai memesan.", style="Muted.TLabel").pack(anchor="w")

            self.entry_login = self.make_field(card, "Email / Username")
            self.entry_password = self.make_field(card, "Password", show="*")
            self.entry_login.insert(0, prefill)
            self.entry_login.bind("<Return>", lambda e: self.entry_password.focus_set())
            self.entry_password.bind("<Return>", lambda e: self.handle_login())
            (self.entry_password if prefill else self.entry_login).focus_set()

            ttk.Button(card, text="Masuk", style="Accent.TButton",
                    command=self.handle_login).pack(fill="x", pady=(16, 8))
            ttk.Separator(card).pack(fill="x", pady=6)
            ttk.Label(card, text="Belum punya akun?", style="Muted.TLabel").pack(anchor="w")
            ttk.Button(card, text="Daftar sekarang",
                    command=lambda: self.show("register")).pack(fill="x", pady=(4, 0))

        def handle_login(self):
            identifier = self.entry_login.get().strip()
            password = self.entry_password.get()
            if not identifier or not password:
                messagebox.showerror("Login Gagal", "Email/username dan password wajib diisi.")
                return
            user = self.users.find_by_login(identifier)
            if user is None or not user.verify_password(password):
                messagebox.showerror("Login Gagal", "Email/username atau password salah.")
                self.entry_password.delete(0, "end")
                return
            self.current_user = user
            self.cart = None
            user.open_home(self)                      # Customer -> menu, Staff -> staff_home

        # ------------------------------------------------------------ register (flowchart: Registrasi User, role customer)
        def registration_screen(self):
            card = self.make_card()
            ttk.Label(card, text="Daftar Akun", style="Title.TLabel").pack(anchor="w")
            ttk.Label(card, text="Akun baru otomatis berperan sebagai pelanggan.",
                    style="Muted.TLabel").pack(anchor="w")

            entry_name = self.make_field(card, "Nama lengkap")
            entry_email = self.make_field(card, "Email")
            entry_phone = self.make_field(card, "Nomor telepon")
            entry_password = self.make_field(card, "Password (min. 6 karakter)", show="*")
            entry_confirm = self.make_field(card, "Ulangi password", show="*")
            entry_name.focus_set()

            def register():
                name = entry_name.get().strip()
                email = entry_email.get().strip().lower()
                phone = re.sub(r"[\s-]", "", entry_phone.get())      # allow spaces and dashes
                password = entry_password.get()

                if not name:
                    messagebox.showerror("Error", "Nama wajib diisi.")
                elif not EMAIL_PATTERN.match(email):
                    messagebox.showerror("Error", "Format email tidak valid.")
                elif not PHONE_PATTERN.match(phone):
                    messagebox.showerror("Error", "Nomor telepon harus nomor Indonesia, contoh: 081234567890 atau +6281234567890.")
                elif len(password) < 6:
                    messagebox.showerror("Error", "Password minimal 6 karakter.")
                elif password != entry_confirm.get():
                    messagebox.showerror("Error", "Konfirmasi password tidak sama.")
                else:
                    phone = re.sub(r"^(\+62|62)", "0", phone)       # store every number as 08xx...
                    try:
                        self.users.create(name, password, "customer", phone=phone, email=email)
                    except ValueError as err:         # e.g. email already registered
                        messagebox.showerror("Error", str(err))
                        return
                    messagebox.showinfo("Berhasil", "Registrasi berhasil. Silakan login.")
                    self.show("login", prefill=email)  # flowchart: register -> login

            entry_confirm.bind("<Return>", lambda e: register())
            ttk.Button(card, text="Daftar", style="Accent.TButton",
                    command=register).pack(fill="x", pady=(16, 8))
            ttk.Button(card, text="Kembali ke login",
                    command=lambda: self.show("login")).pack(fill="x")