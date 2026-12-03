import tkinter as tk
from tkinter import ttk, messagebox

from models.payment import CashPayment, EWalletPayment, TransferPayment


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

    DELIVERY_FEE = 10000  # TODO: tanya tim, ongkir flat atau beda per kurir/opsi

    PAYMENT_METHODS = {
        "Tunai (Cash)": CashPayment,
        "E-Wallet": EWalletPayment,
        "Transfer Bank": TransferPayment,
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
        tax = round(sub_total * self.order_repo.TAX_RATE)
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
        self.refresh()
