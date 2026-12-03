import tkinter as tk
from tkinter import ttk, messagebox

from models.address import Address


class AddressFrame(tk.Frame):
    """CRUD alamat milik 1 customer.

    on_select: (opsional) fungsi yang dipanggil dengan objek Address saat user
               klik 2x sebuah alamat. Berguna buat CheckoutFrame.
    TODO: kalau tim punya BaseFrame (nomor 1), ganti `tk.Frame` jadi `BaseFrame`
          dan sesuaikan __init__-nya.
    """

    def __init__(self, parent, address_repo, user_id, on_select=None):
        super().__init__(parent)
        self.repo = address_repo
        self.user_id = user_id
        self.on_select = on_select
        self.selected_id = None
        self._addresses = {}

        self._build_form()
        self._build_table()
        self.refresh()

    # ---------- UI ----------
    def _build_form(self):
        form = tk.LabelFrame(self, text="Data Alamat", padx=10, pady=10)
        form.pack(fill="x", padx=10, pady=(10, 5))

        tk.Label(form, text="Label").grid(row=0, column=0, sticky="w")
        self.label_var = tk.StringVar()
        tk.Entry(form, textvariable=self.label_var, width=30).grid(row=0, column=1, padx=5, pady=2)

        tk.Label(form, text="Kota").grid(row=1, column=0, sticky="w")
        self.city_var = tk.StringVar()
        tk.Entry(form, textvariable=self.city_var, width=30).grid(row=1, column=1, padx=5, pady=2)

        tk.Label(form, text="Alamat lengkap").grid(row=2, column=0, sticky="nw")
        self.address_text = tk.Text(form, width=40, height=3)
        self.address_text.grid(row=2, column=1, padx=5, pady=2)

        btns = tk.Frame(form)
        btns.grid(row=3, column=0, columnspan=2, pady=(8, 0))
        tk.Button(btns, text="Tambah", width=10, command=self.add).pack(side="left", padx=3)
        tk.Button(btns, text="Update", width=10, command=self.update).pack(side="left", padx=3)
        tk.Button(btns, text="Hapus", width=10, command=self.delete).pack(side="left", padx=3)
        tk.Button(btns, text="Kosongkan", width=10, command=self.clear_form).pack(side="left", padx=3)

    def _build_table(self):
        cols = ("label", "city", "full_address")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=8)
        self.tree.heading("label", text="Label")
        self.tree.heading("city", text="Kota")
        self.tree.heading("full_address", text="Alamat")
        self.tree.column("label", width=100)
        self.tree.column("city", width=100)
        self.tree.column("full_address", width=350)
        self.tree.pack(fill="both", expand=True, padx=10, pady=(5, 10))
        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)
        self.tree.bind("<Double-1>", self._on_double_click)

    # ---------- helpers ----------
    def _read_form(self):
        full_address = self.address_text.get("1.0", "end").strip()
        label = self.label_var.get().strip() or None
        city = self.city_var.get().strip() or None
        if not full_address:
            messagebox.showwarning("Validasi", "Alamat lengkap wajib diisi.")
            return None
        return full_address, label, city

    def clear_form(self):
        self.selected_id = None
        self.label_var.set("")
        self.city_var.set("")
        self.address_text.delete("1.0", "end")
        self.tree.selection_remove(self.tree.selection())

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        self._addresses = {}
        try:
            for a in self.repo.get_by_user(self.user_id):
                self._addresses[a.address_id] = a
                self.tree.insert("", "end", iid=str(a.address_id),
                                 values=(a.label or "-", a.city or "-", a.full_address))
        except Exception as e:
            messagebox.showerror("Error", f"Gagal memuat alamat:\n{e}")

    def _on_row_select(self, _event):
        sel = self.tree.selection()
        if not sel:
            return
        a = self._addresses[int(sel[0])]
        self.selected_id = a.address_id
        self.label_var.set(a.label or "")
        self.city_var.set(a.city or "")
        self.address_text.delete("1.0", "end")
        self.address_text.insert("1.0", a.full_address)

    def _on_double_click(self, _event):
        if self.on_select and self.selected_id:
            self.on_select(self._addresses[self.selected_id])

    # ---------- actions ----------
    def add(self):
        data = self._read_form()
        if not data:
            return
        try:
            self.repo.create(Address(self.user_id, *data))
            self.refresh()
            self.clear_form()
            messagebox.showinfo("Berhasil", "Alamat ditambahkan.")
        except Exception as e:
            messagebox.showerror("Error", f"Gagal menambah alamat:\n{e}")

    def update(self):
        if not self.selected_id:
            messagebox.showwarning("Pilih alamat", "Pilih alamat dari tabel dulu.")
            return
        data = self._read_form()
        if not data:
            return
        full_address, label, city = data
        try:
            self.repo.update(Address(self.user_id, full_address, label, city, self.selected_id))
            self.refresh()
            messagebox.showinfo("Berhasil", "Alamat diperbarui.")
        except Exception as e:
            messagebox.showerror("Error", f"Gagal memperbarui alamat:\n{e}")

    def delete(self):
        if not self.selected_id:
            messagebox.showwarning("Pilih alamat", "Pilih alamat dari tabel dulu.")
            return
        if not messagebox.askyesno("Konfirmasi", "Hapus alamat ini?"):
            return
        try:
            self.repo.delete(self.selected_id)
            self.refresh()
            self.clear_form()
        except ValueError as e:  # alamat sudah dipakai di pesanan
            messagebox.showwarning("Tidak bisa dihapus", str(e))
        except Exception as e:
            messagebox.showerror("Error", f"Gagal menghapus alamat:\n{e}")
