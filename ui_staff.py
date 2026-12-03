import tkinter as tk
from tkinter import ttk, messagebox

from order import ORDER_STATUSES


# ======================================================================
# staff_frames.py
# ======================================================================

class StaffHomeFrame(tk.Frame):
    def __init__(self, parent, navigate, on_logout=None, staff=None):
        super().__init__(parent, padx=40, pady=30)
        can = (lambda permission: True) if staff is None else staff.can
        tk.Label(self, text="Staff Home Screen", font=("Segoe UI", 16, "bold")).pack(pady=(0, 20))

        buttons = []
        if can("view_orders"):
            buttons.append(("Order Management", lambda: navigate("orders")))
        if can("manage_menu"):
            buttons.append(("Manage Menu (CRUD)", lambda: navigate("menu")))
        elif can("toggle_availability"):
            buttons.append(("Menu Availability", lambda: navigate("menu")))
        if can("manage_couriers"):
            buttons.append(("Manage Couriers (CRUD)", lambda: navigate("couriers")))
        if can("manage_staff"):
            buttons.append(("Manage Staff Accounts (CRUD)", lambda: navigate("staff")))
        if can("view_report"):
            buttons.append(("Aggregation Report", lambda: navigate("report")))
        for label, cmd in buttons:
            tk.Button(self, text=label, width=28, pady=6, command=cmd).pack(pady=5)

        if on_logout:
            tk.Button(self, text="Logout", width=28, pady=6, command=on_logout).pack(pady=(15, 0))


class OrderManageFrame(tk.Frame):
    STATUSES = ORDER_STATUSES

    def __init__(self, parent, staff_repo, on_back=None, staff=None):
        super().__init__(parent)
        self.repo = staff_repo
        self.staff = staff                      # the logged-in Staff (decides what is allowed)
        self._can = (lambda permission: True) if staff is None else staff.can
        self._statuses = self.STATUSES if staff is None else staff.allowed_statuses(self.STATUSES)

        cols = ("ID", "Customer", "Sub Total", "Tax", "Total", "Status", "Order Time")
        self.tree = ttk.Treeview(self, columns=cols, show="headings")
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=105, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        ctrl = tk.Frame(self, pady=8)
        ctrl.pack(fill="x", padx=10)
        tk.Label(ctrl, text="Status:").pack(side="left")
        self.status_var = tk.StringVar(value=self._statuses[0] if self._statuses else "")
        ttk.Combobox(ctrl, textvariable=self.status_var, values=self._statuses, state="readonly", width=16).pack(side="left", padx=5)

        if self._statuses:
            tk.Button(ctrl, text="Update Status", command=lambda: self._change_status(self.status_var.get())).pack(side="left", padx=4)
        if self._can("cancel_order"):
            tk.Button(ctrl, text="Cancel Order", command=lambda: self._change_status("cancelled")).pack(side="left", padx=4)
        if self._can("delete_order"):
            tk.Button(ctrl, text="Delete Order", command=self._delete_order).pack(side="left", padx=4)
        tk.Button(ctrl, text="Refresh", command=self.load_orders).pack(side="left", padx=4)
        if on_back:
            tk.Button(ctrl, text="Back", command=on_back).pack(side="right")

        self.load_orders()

    def _selected_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select Order", "Please select an order first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def load_orders(self):
        self.tree.delete(*self.tree.get_children())
        for row in self.repo.get_all_orders():
            self.tree.insert("", "end", values=row)

    def _change_status(self, new_status):
        order_id = self._selected_id()
        if order_id is None:
            return
        allowed = self._can("cancel_order") if new_status == "cancelled" else new_status in self._statuses
        if not allowed:
            messagebox.showerror("Not allowed", f"Your role cannot set the status '{new_status}'.")
            return
        try:
            self.repo.update_order_status(order_id, new_status,
                                          staff_id=None if self.staff is None else self.staff.user_id)
            self.load_orders()
        except Exception as e:
            if isinstance(e, LookupError):
                self.load_orders()
            messagebox.showerror("Error", str(e))

    def _delete_order(self):
        order_id = self._selected_id()
        if order_id is None:
            return
        if not self._can("delete_order"):
            messagebox.showerror("Not allowed", "Only a manager can delete orders.")
            return
        if not messagebox.askyesno("Confirm", f"Permanently delete order #{order_id}?"):
            return
        try:
            self.repo.delete_order(order_id)
            self.load_orders()
        except Exception as e:
            if isinstance(e, LookupError):
                self.load_orders()
            messagebox.showerror("Error", str(e))


class CourierManageFrame(tk.Frame):
    def __init__(self, parent, staff_repo, on_back=None):
        super().__init__(parent)
        self.repo = staff_repo
        self.selected_id = None

        form = tk.Frame(self, padx=10, pady=8)
        form.pack(fill="x")
        tk.Label(form, text="Contact:").grid(row=0, column=0, sticky="w")
        self.ent_contact = tk.Entry(form, width=25)
        self.ent_contact.grid(row=0, column=1, padx=5)
        tk.Label(form, text="Delivery Options:").grid(row=0, column=2, sticky="w")
        self.ent_options = tk.Entry(form, width=25)
        self.ent_options.grid(row=0, column=3, padx=5)

        cols = ("ID", "Contact", "Delivery Options")
        self.tree = ttk.Treeview(self, columns=cols, show="headings")
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=180, anchor="center")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)

        btns = tk.Frame(self, pady=8)
        btns.pack(fill="x", padx=10)
        tk.Button(btns, text="Add", command=self._add).pack(side="left", padx=4)
        tk.Button(btns, text="Update", command=self._update).pack(side="left", padx=4)
        tk.Button(btns, text="Delete", command=self._delete).pack(side="left", padx=4)
        tk.Button(btns, text="Clear", command=self._clear).pack(side="left", padx=4)
        if on_back:
            tk.Button(btns, text="Back", command=on_back).pack(side="right")

        self.load_couriers()

    def load_couriers(self):
        self.tree.delete(*self.tree.get_children())
        for row in self.repo.get_all_couriers():
            self.tree.insert("", "end", values=row)

    def _on_select(self, _):
        sel = self.tree.selection()
        if not sel:
            return
        vals = self.tree.item(sel[0])["values"]
        self.selected_id = vals[0]
        self.ent_contact.delete(0, "end")
        self.ent_contact.insert(0, vals[1])
        self.ent_options.delete(0, "end")
        self.ent_options.insert(0, vals[2] or "")

    def _add(self):
        try:
            self.repo.add_courier(self.ent_contact.get().strip(), self.ent_options.get().strip())
            self._clear()
            self.load_couriers()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _update(self):
        if self.selected_id is None:
            return
        try:
            self.repo.update_courier(self.selected_id, self.ent_contact.get().strip(), self.ent_options.get().strip())
            self._clear()
            self.load_couriers()
        except Exception as e:
            if isinstance(e, LookupError):
                self._clear()
                self.load_couriers()
            messagebox.showerror("Error", str(e))

    def _delete(self):
        if self.selected_id is None:
            return
        try:
            self.repo.delete_courier(self.selected_id)
            self._clear()
            self.load_couriers()
        except Exception as e:
            if isinstance(e, LookupError):
                self._clear()
                self.load_couriers()
            messagebox.showerror("Error", str(e))

    def _clear(self):
        self.selected_id = None
        self.ent_contact.delete(0, "end")
        self.ent_options.delete(0, "end")


class StaffManageFrame(tk.Frame):
    def __init__(self, parent, staff_repo, on_back=None):
        super().__init__(parent)
        self.repo = staff_repo
        self.selected_id = None

        form = tk.Frame(self, padx=10, pady=8)
        form.pack(fill="x")
        self.ent_name = self._field(form, "Name:", 0, 0)
        self.ent_user = self._field(form, "Username:", 0, 2)
        self.ent_pass = self._field(form, "Password:", 1, 0, show="*")
        self.ent_role = self._field(form, "Role:", 1, 2)

        cols = ("ID", "Name", "Username", "Role")
        self.tree = ttk.Treeview(self, columns=cols, show="headings")
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150, anchor="center")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)

        btns = tk.Frame(self, pady=8)
        btns.pack(fill="x", padx=10)
        tk.Button(btns, text="Add", command=self._add).pack(side="left", padx=4)
        tk.Button(btns, text="Update", command=self._update).pack(side="left", padx=4)
        tk.Button(btns, text="Delete", command=self._delete).pack(side="left", padx=4)
        tk.Button(btns, text="Clear", command=self._clear).pack(side="left", padx=4)
        if on_back:
            tk.Button(btns, text="Back", command=on_back).pack(side="right")

        self.load_staff()

    def _field(self, parent, label, row, col, show=None):
        tk.Label(parent, text=label).grid(row=row, column=col, sticky="w", pady=2)
        ent = tk.Entry(parent, width=22, show=show or "")
        ent.grid(row=row, column=col + 1, padx=5, pady=2)
        return ent

    def load_staff(self):
        self.tree.delete(*self.tree.get_children())
        for row in self.repo.get_all_staff():
            self.tree.insert("", "end", values=row)

    def _on_select(self, _):
        sel = self.tree.selection()
        if not sel:
            return
        vals = self.tree.item(sel[0])["values"]
        self.selected_id = vals[0]
        for ent, val in ((self.ent_name, vals[1]), (self.ent_user, vals[2]), (self.ent_role, vals[3])):
            ent.delete(0, "end")
            ent.insert(0, val or "")
        self.ent_pass.delete(0, "end")

    def _add(self):
        try:
            self.repo.add_staff(
                self.ent_name.get().strip(),
                self.ent_user.get().strip(),
                self.ent_pass.get(),
                self.ent_role.get().strip(),
            )
            self._clear()
            self.load_staff()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _update(self):
        if self.selected_id is None:
            return
        try:
            self.repo.update_staff(
                self.selected_id,
                self.ent_name.get().strip(),
                self.ent_user.get().strip(),
                self.ent_role.get().strip(),
                password=self.ent_pass.get() or None,
            )
            self._clear()
            self.load_staff()
        except Exception as e:
            if isinstance(e, LookupError):
                self._clear()
                self.load_staff()
            messagebox.showerror("Error", str(e))

    def _delete(self):
        if self.selected_id is None:
            return
        try:
            self.repo.delete_staff(self.selected_id)
            self._clear()
            self.load_staff()
        except Exception as e:
            if isinstance(e, LookupError):
                self._clear()
                self.load_staff()
            messagebox.showerror("Error", str(e))

    def _clear(self):
        self.selected_id = None
        for ent in (self.ent_name, self.ent_user, self.ent_pass, self.ent_role):
            ent.delete(0, "end")


# ======================================================================
# report_frame.py
# ======================================================================

class ReportFrame(tk.Frame):
    def __init__(self, parent, report_repo, on_back=None):
        super().__init__(parent)
        self.report_repo = report_repo
        self.on_back = on_back

        # Top KPI Summary
        kpi = tk.Frame(self, padx=10, pady=10)
        kpi.pack(fill="x")
        self.lbl_orders = tk.Label(kpi, font=("Segoe UI", 11, "bold"))
        self.lbl_revenue = tk.Label(kpi, font=("Segoe UI", 11, "bold"))
        self.lbl_tax = tk.Label(kpi, font=("Segoe UI", 11, "bold"))
        self.lbl_avg = tk.Label(kpi, font=("Segoe UI", 11, "bold"))

        self.lbl_orders.grid(row=0, column=0, sticky="w", padx=10)
        self.lbl_revenue.grid(row=0, column=1, sticky="w", padx=10)
        self.lbl_tax.grid(row=1, column=0, sticky="w", padx=10)
        self.lbl_avg.grid(row=1, column=1, sticky="w", padx=10)

        # Tabs
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=5)

        self.status_tree = self._make_tab(nb, "Orders by Status", ("Status", "Orders", "Sub Total", "Tax", "Total"))
        self.items_tree = self._make_tab(nb, "Top Selling Items", ("Item", "Type", "Qty Sold", "Total Sales"))
        self.pay_tree = self._make_tab(nb, "Payment Summary", ("Method", "Status", "Transactions", "Amount"))

        # Bottom Controls
        btns = tk.Frame(self, pady=8)
        btns.pack(fill="x")
        tk.Button(btns, text="Refresh", command=self.load_data).pack(side="left", padx=10)
        if on_back:
            tk.Button(btns, text="Back", command=on_back).pack(side="right", padx=10)

        self.load_data()

    def _make_tab(self, notebook, title, columns):
        tab = tk.Frame(notebook)
        notebook.add(tab, text=title)
        tree = ttk.Treeview(tab, columns=columns, show="headings")
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=120, anchor="center")
        tree.pack(fill="both", expand=True)
        return tree

    def _fill_tree(self, tree, rows):
        tree.delete(*tree.get_children())
        for row in rows:
            tree.insert("", "end", values=row)

    def load_data(self):
        try:
            total_orders, total_rev, total_tax, avg_order = self.report_repo.get_overall_summary()
            self.lbl_orders.config(text=f"Total Orders: {int(total_orders)}")
            self.lbl_revenue.config(text=f"Total Revenue: Rp {total_rev:,.0f}")
            self.lbl_tax.config(text=f"Total Tax: Rp {total_tax:,.0f}")
            self.lbl_avg.config(text=f"Avg Order: Rp {avg_order:,.0f}")

            self._fill_tree(self.status_tree, self.report_repo.get_order_summary_by_status())
            self._fill_tree(self.items_tree, self.report_repo.get_top_selling_items())
            self._fill_tree(self.pay_tree, self.report_repo.get_payment_summary())
        except Exception as e:
            messagebox.showerror("Error", str(e))
