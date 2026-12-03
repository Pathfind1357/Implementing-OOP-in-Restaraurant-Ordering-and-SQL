import tkinter as tk
from tkinter import ttk, messagebox


def rupiah(n):
    return "Rp" + f"{int(n):,}".replace(",", ".")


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
