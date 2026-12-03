import tkinter as tk
from tkinter import ttk, messagebox

from address import Address
from cart import calc_tax
from payment import CardPayment, CashPayment, EWalletPayment, QRISPayment, TransferPayment


# ======================================================================
# addressframe.py
# ======================================================================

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


# ======================================================================
# checkoutframe.py
# ======================================================================

def rupiah(n):
    return "Rp" + f"{int(n):,}".replace(",", ".")


class CheckoutFrame(tk.Frame):
    """Layar checkout: ringkasan keranjang, pilih alamat, kurir, pembayaran, lalu buat pesanan.

    Parameter:
      order_repo, address_repo, courier_repo : repository milik nomor 3
      user_id          : id customer yang sedang login (dari nomor 1)
      get_cart_items   : fungsi tanpa argumen yang return list of dict (dari Cart nomor 2):
                         {"name": str, "item_id": int|None, "package_item_id": int|None,
                          "unit_price": int, "quantity": int, "notes": str|None}
      on_order_placed  : (opsional) fungsi(order_id) dipanggil setelah sukses,
                         misal buat kosongin Cart & pindah ke OrderStatusFrame
      on_manage_address: (opsional) fungsi buat pindah ke AddressFrame

    TODO: kalau tim punya BaseFrame (nomor 1), ganti `tk.Frame` jadi `BaseFrame`.
    """

    DELIVERY_FEE = 10000  # team decision: flat fee for every courier and delivery option

    PAYMENT_METHODS = {
        "Cash": CashPayment,
        "QRIS": QRISPayment,
        "E-Wallet": EWalletPayment,
        "Bank Transfer": TransferPayment,
        "Debit Card": CardPayment,
    }

    def __init__(self, parent, order_repo, address_repo, courier_repo, user_id,
                 get_cart_items, on_order_placed=None, on_manage_address=None):
        super().__init__(parent)
        self.order_repo = order_repo
        self.address_repo = address_repo
        self.courier_repo = courier_repo
        self.user_id = user_id
        self.get_cart_items = get_cart_items
        self.on_order_placed = on_order_placed
        self.on_manage_address = on_manage_address

        self._cart = []
        self._addresses = []
        self._couriers = []

        self._build_cart_section()
        self._build_delivery_section()
        self._build_summary_section()
        self.refresh()

    # ---------- UI ----------
    def _build_cart_section(self):
        tk.Label(self, text="Checkout", font=("Arial", 14, "bold")).pack(anchor="w", padx=10, pady=(10, 0))
        cols = ("name", "qty", "price", "subtotal")
        self.cart_tree = ttk.Treeview(self, columns=cols, show="headings", height=6)
        for col, text, w in (("name", "Item", 220), ("qty", "Qty", 50),
                             ("price", "Harga", 100), ("subtotal", "Subtotal", 110)):
            self.cart_tree.heading(col, text=text)
            self.cart_tree.column(col, width=w)
        self.cart_tree.pack(fill="x", padx=10, pady=5)

    def _build_delivery_section(self):
        box = tk.LabelFrame(self, text="Pengiriman & Pembayaran", padx=10, pady=10)
        box.pack(fill="x", padx=10, pady=5)

        tk.Label(box, text="Alamat").grid(row=0, column=0, sticky="w")
        self.address_combo = ttk.Combobox(box, state="readonly", width=50)
        self.address_combo.grid(row=0, column=1, padx=5, pady=3)
        if self.on_manage_address:
            tk.Button(box, text="Kelola Alamat", command=self.on_manage_address).grid(row=0, column=2, padx=3)

        tk.Label(box, text="Kurir").grid(row=1, column=0, sticky="w")
        self.courier_combo = ttk.Combobox(box, state="readonly", width=50)
        self.courier_combo.grid(row=1, column=1, padx=5, pady=3)

        tk.Label(box, text="Pembayaran").grid(row=2, column=0, sticky="w")
        self.payment_combo = ttk.Combobox(box, state="readonly", width=50,
                                          values=list(self.PAYMENT_METHODS.keys()))
        self.payment_combo.grid(row=2, column=1, padx=5, pady=3)
        self.payment_combo.current(0)

    def _build_summary_section(self):
        box = tk.Frame(self)
        box.pack(fill="x", padx=10, pady=5)
        self.sub_var = tk.StringVar()
        self.tax_var = tk.StringVar()
        self.fee_var = tk.StringVar()
        self.total_var = tk.StringVar()
        for r, (text, var, bold) in enumerate((
                ("Subtotal", self.sub_var, False), ("Pajak", self.tax_var, False),
                ("Ongkir", self.fee_var, False), ("Total Bayar", self.total_var, True))):
            font = ("Arial", 11, "bold") if bold else ("Arial", 10)
            tk.Label(box, text=text, font=font).grid(row=r, column=0, sticky="w")
            tk.Label(box, textvariable=var, font=font).grid(row=r, column=1, sticky="e", padx=20)

        tk.Button(self, text="Buat Pesanan", width=20, command=self.place_order).pack(pady=10)

    # ---------- data ----------
    def refresh(self):
        """Panggil ulang tiap layar ini ditampilkan (isi keranjang / alamat bisa berubah)."""
        try:
            self._cart = list(self.get_cart_items())
            self._addresses = self.address_repo.get_by_user(self.user_id)
            self._couriers = self.courier_repo.get_all()
        except Exception as e:
            messagebox.showerror("Error", f"Gagal memuat data checkout:\n{e}")
            return

        self.cart_tree.delete(*self.cart_tree.get_children())
        for i in self._cart:
            self.cart_tree.insert("", "end", values=(
                i.get("name", "-"), i["quantity"], rupiah(i["unit_price"]),
                rupiah(i["unit_price"] * i["quantity"])))

        self.address_combo["values"] = [a.short() for a in self._addresses]
        if self._addresses:
            self.address_combo.current(0)
        else:
            self.address_combo.set("")

        self.courier_combo["values"] = [
            f"#{c.id_courier} - {c.contact}" + (f" ({c.delivery_options})" if c.delivery_options else "")
            for c in self._couriers]
        if self._couriers:
            self.courier_combo.current(0)
        else:
            self.courier_combo.set("")

        self._update_summary()

    def _calc_totals(self):
        sub_total = sum(i["unit_price"] * i["quantity"] for i in self._cart)
        tax = calc_tax(sub_total)
        total_pay = sub_total + tax + self.DELIVERY_FEE
        return sub_total, tax, total_pay

    def _update_summary(self):
        sub_total, tax, total_pay = self._calc_totals()
        self.sub_var.set(rupiah(sub_total))
        self.tax_var.set(rupiah(tax))
        self.fee_var.set(rupiah(self.DELIVERY_FEE))
        self.total_var.set(rupiah(total_pay))

    # ---------- action ----------
    def place_order(self):
        if not self._cart:
            messagebox.showwarning("Keranjang kosong", "Tambahkan item ke keranjang dulu.")
            return
        a_idx = self.address_combo.current()
        if a_idx < 0:
            messagebox.showwarning("Alamat", "Pilih alamat pengiriman dulu (atau tambahkan alamat baru).")
            return
        c_idx = self.courier_combo.current()
        if c_idx < 0:
            messagebox.showwarning("Kurir", "Pilih kurir dulu.")
            return
        pay_cls = self.PAYMENT_METHODS.get(self.payment_combo.get())
        if pay_cls is None:
            messagebox.showwarning("Pembayaran", "Pilih metode pembayaran.")
            return

        _, _, total_pay = self._calc_totals()
        if not messagebox.askyesno("Konfirmasi", f"Buat pesanan dengan total {rupiah(total_pay)}?"):
            return

        items = [{k: i.get(k) for k in ("item_id", "package_item_id", "unit_price", "quantity", "notes")}
                 for i in self._cart]
        try:
            order_id = self.order_repo.place_order(
                customer_id=self.user_id,
                cart_items=items,
                address_id=self._addresses[a_idx].address_id,
                courier_id=self._couriers[c_idx].id_courier,
                payment=pay_cls(total_pay),
                delivery_fee=self.DELIVERY_FEE,
            )
        except ValueError as e:
            messagebox.showwarning("Data tidak valid", str(e))
            return
        except Exception as e:
            messagebox.showerror("Error", f"Gagal membuat pesanan:\n{e}")
            return

        messagebox.showinfo("Berhasil", f"Pesanan #{order_id} berhasil dibuat.")
        if self.on_order_placed:
            self.on_order_placed(order_id)
            return
        self.refresh()


# ======================================================================
# orderstatusframe.py
# ======================================================================



class OrderStatusFrame(tk.Frame):
    """Riwayat & status pesanan milik 1 customer, plus tombol batalkan.

    TODO: kalau tim punya BaseFrame (nomor 1), ganti `tk.Frame` jadi `BaseFrame`.
    """

    def __init__(self, parent, order_repo, customer_id):
        super().__init__(parent)
        self.repo = order_repo
        self.customer_id = customer_id
        self._orders = {}

        self._build_orders_table()
        self._build_detail_table()
        self._build_buttons()
        self.refresh()

    # ---------- UI ----------
    def _build_orders_table(self):
        tk.Label(self, text="Pesanan Saya", font=("Arial", 12, "bold")).pack(anchor="w", padx=10, pady=(10, 0))
        cols = ("order_id", "time", "status", "method", "total")
        self.orders_tree = ttk.Treeview(self, columns=cols, show="headings", height=7)
        for col, text, w in (("order_id", "No. Order", 80), ("time", "Waktu", 150),
                             ("status", "Status", 100), ("method", "Pembayaran", 100),
                             ("total", "Total Bayar", 120)):
            self.orders_tree.heading(col, text=text)
            self.orders_tree.column(col, width=w)
        self.orders_tree.pack(fill="x", padx=10, pady=5)
        self.orders_tree.bind("<<TreeviewSelect>>", self._on_order_select)

    def _build_detail_table(self):
        tk.Label(self, text="Detail Pesanan", font=("Arial", 11, "bold")).pack(anchor="w", padx=10)
        cols = ("item", "qty", "price", "notes")
        self.detail_tree = ttk.Treeview(self, columns=cols, show="headings", height=6)
        for col, text, w in (("item", "Item", 200), ("qty", "Qty", 50),
                             ("price", "Harga", 100), ("notes", "Catatan", 200)):
            self.detail_tree.heading(col, text=text)
            self.detail_tree.column(col, width=w)
        self.detail_tree.pack(fill="both", expand=True, padx=10, pady=5)

    def _build_buttons(self):
        bar = tk.Frame(self)
        bar.pack(pady=(0, 10))
        tk.Button(bar, text="Refresh", width=12, command=self.refresh).pack(side="left", padx=4)
        tk.Button(bar, text="Batalkan Pesanan", width=16, command=self.cancel).pack(side="left", padx=4)

    # ---------- data ----------
    def refresh(self):
        self.orders_tree.delete(*self.orders_tree.get_children())
        self.detail_tree.delete(*self.detail_tree.get_children())
        self._orders = {}
        try:
            for o in self.repo.get_by_customer(self.customer_id):
                self._orders[o["order_id"]] = o
                pay_total = o["amount"] if o["amount"] is not None else o["total"]
                self.orders_tree.insert("", "end", iid=str(o["order_id"]), values=(
                    o["order_id"],
                    o["order_time"].strftime("%d-%m-%Y %H:%M"),
                    o["status"],
                    o["method"] or "-",
                    rupiah(pay_total),
                ))
        except Exception as e:
            messagebox.showerror("Error", f"Gagal memuat pesanan:\n{e}")

    def _selected_order_id(self):
        sel = self.orders_tree.selection()
        return int(sel[0]) if sel else None

    def _on_order_select(self, _event):
        order_id = self._selected_order_id()
        if order_id is None:
            return
        self.detail_tree.delete(*self.detail_tree.get_children())
        try:
            for d in self.repo.get_details(order_id):
                self.detail_tree.insert("", "end", values=(
                    d["item_name"], d["quantity"], rupiah(d["unit_price"]), d["notes"] or "-"))
        except Exception as e:
            messagebox.showerror("Error", f"Gagal memuat detail:\n{e}")

    def cancel(self):
        order_id = self._selected_order_id()
        if order_id is None:
            messagebox.showwarning("Pilih pesanan", "Pilih pesanan dari tabel dulu.")
            return
        if not messagebox.askyesno("Konfirmasi", f"Batalkan pesanan #{order_id}?"):
            return
        try:
            self.repo.cancel_order(order_id)
            self.refresh()
            messagebox.showinfo("Berhasil", "Pesanan dibatalkan.")
        except ValueError as e:  # sudah diproses
            messagebox.showwarning("Tidak bisa dibatalkan", str(e))
        except Exception as e:
            messagebox.showerror("Error", f"Gagal membatalkan pesanan:\n{e}")