import tkinter as tk
from tkinter import ttk, messagebox
from staff import STAFF_ROLES, StaffRepository, ReportRepository


def _create_table(parent, columns, widths=None):
    container = tk.Frame(parent)
    tree = ttk.Treeview(container, columns=columns, show="headings")
    widths = widths or {}
    for column in columns:
        tree.heading(column, text=column)
        tree.column(
            column,
            anchor="center",
            width=widths.get(column, 120),
            minwidth=50,
            stretch=True,
        )

    vertical_scrollbar = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
    horizontal_scrollbar = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
    tree.configure(
        yscrollcommand=vertical_scrollbar.set,
        xscrollcommand=horizontal_scrollbar.set,
    )
    container.grid_rowconfigure(0, weight=1)
    container.grid_columnconfigure(0, weight=1)
    tree.grid(row=0, column=0, sticky="nsew")
    vertical_scrollbar.grid(row=0, column=1, sticky="ns")
    horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
    return container, tree


def _pack_responsive(bar, widgets, padx=4, pady=4):
    configured_columns = [0]

    def layout(_event=None):
        available_width = bar.winfo_width()
        if available_width <= 1:
            return

        for column in range(configured_columns[0]):
            bar.grid_columnconfigure(column, weight=0)

        for widget in widgets:
            widget.grid_forget()

        row = 0
        column = 0
        used_width = 0
        active_columns = set()
        for widget in widgets:
            requested_width = widget.winfo_reqwidth() + 2 * padx
            if column and used_width + requested_width > available_width:
                row += 1
                column = 0
                used_width = 0
            widget.grid(row=row, column=column, padx=padx, pady=pady, sticky="ew")
            active_columns.add(column)
            used_width += requested_width
            column += 1
        configured_columns[0] = max(configured_columns[0], column)
        for column in range(configured_columns[0]):
            if column in active_columns:
                bar.grid_columnconfigure(column, weight=1)

    bar.bind("<Configure>", layout)


def _run_with_validation(parent, action):
    try:
        action()
    except ValueError as exc:
        messagebox.showwarning("Missing information", str(exc), parent=parent)
        return False
    return True


class OrderManageFrame(tk.Frame):
    def __init__(self, parent, repo: StaffRepository, on_back=None):
        super().__init__(parent)
        self.repo = repo

        cols = ("ID", "Customer", "Total", "Status", "Time")
        table, self.tree = _create_table(self, cols)
        table.pack(fill="both", expand=True, padx=10, pady=8)

        bar = tk.Frame(self)
        self.status_var = tk.StringVar(value="processing")
        controls = [ttk.Combobox(
            bar, textvariable=self.status_var, width=16, state="readonly",
            values=["pending", "processing", "out_for_delivery", "completed", "cancelled"]
        )]
        controls.extend((
            tk.Button(bar, text="Update Status", command=lambda: self._set_status(self.status_var.get())),
            tk.Button(bar, text="Cancel", command=lambda: self._set_status("cancelled")),
            tk.Button(bar, text="Delete", command=self._delete),
            tk.Button(bar, text="Refresh", command=self.load_orders),
        ))
        if on_back:
            controls.append(tk.Button(bar, text="Back", command=on_back))
        bar.pack(fill="x", pady=8)
        _pack_responsive(bar, controls)
        self.load_orders()

    def _selected_id(self):
        sel = self.tree.selection()
        return self.tree.item(sel[0])["values"][0] if sel else None

    def load_orders(self):
        self.tree.delete(*self.tree.get_children())
        for row in self.repo.get_all_orders():
            self.tree.insert("", "end", values=row)

    def _set_status(self, status):
        oid = self._selected_id()
        if oid:
            self.repo.update_order_status(oid, status)
            self.load_orders()

    def _delete(self):
        oid = self._selected_id()
        if oid and messagebox.askyesno("Confirm", f"Delete order #{oid}?"):
            self.repo.delete_order(oid)
            self.load_orders()


class CourierManageFrame(tk.Frame):
    def __init__(self, parent, repo: StaffRepository, on_back=None):
        super().__init__(parent)
        self.repo = repo
        self.courier_rows = []

        search_bar = tk.Frame(self)
        search_bar.pack(fill="x", padx=10, pady=(10, 4))
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(search_bar, textvariable=self.search_var)
        search_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        search_entry.bind("<Return>", lambda _event: self._apply_search())
        tk.Button(search_bar, text="Search", command=self._apply_search).pack(side="left", padx=3)
        tk.Button(search_bar, text="Clear", command=self._clear_search).pack(side="left", padx=3)

        cols = ("ID", "Contact", "Delivery Options")
        table, self.tree = _create_table(self, cols, {"Contact": 180, "Delivery Options": 220})
        table.pack(fill="both", expand=True, padx=10, pady=6)

        bar = tk.Frame(self)
        controls = [
            tk.Button(bar, text="Add Courier", command=self._add),
            tk.Button(bar, text="Update", command=self._update),
            tk.Button(bar, text="Delete", command=self._delete),
        ]
        if on_back:
            controls.append(tk.Button(bar, text="Back", command=on_back))
        bar.pack(fill="x", pady=6)
        _pack_responsive(bar, controls)
        self.load()

    def load(self):
        self.courier_rows = self.repo.get_all_couriers()
        self._apply_search()

    def _apply_search(self):
        query = self.search_var.get().strip().casefold()
        self.tree.delete(*self.tree.get_children())
        for row in self.courier_rows:
            searchable_text = " ".join(str(value) for value in row).casefold()
            if query in searchable_text:
                self.tree.insert("", "end", values=row)

    def _clear_search(self):
        self.search_var.set("")
        self._apply_search()

    def _add(self):
        self._open_courier_dialog()

    def _update(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Select a courier", "Select a courier to update.", parent=self)
            return
        self._open_courier_dialog(self.tree.item(selection[0])["values"])

    def _delete(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Select a courier", "Select a courier to delete.", parent=self)
            return
        courier_id = self.tree.item(selection[0])["values"][0]
        if messagebox.askyesno("Confirm", f"Delete courier #{courier_id}?", parent=self):
            self.repo.delete_courier(courier_id)
            self.load()

    def _open_courier_dialog(self, courier=None):
        is_edit = courier is not None
        dialog = tk.Toplevel(self)
        dialog.title("Update Courier" if is_edit else "Add Courier")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        form = tk.Frame(dialog, padx=12, pady=12)
        form.pack(fill="both", expand=True)
        form.grid_columnconfigure(1, weight=1)
        values = {
            "Contact": (courier[1] or "") if is_edit else "",
            "Delivery Options": (courier[2] or "") if is_edit else "",
        }
        entries = {}
        for row, field in enumerate(("Contact", "Delivery Options")):
            tk.Label(form, text=f"{field}:").grid(row=row, column=0, sticky="e", padx=5, pady=3)
            entry = tk.Entry(form)
            entry.grid(row=row, column=1, sticky="ew", padx=5, pady=3)
            entry.insert(0, values[field])
            entries[field] = entry

        buttons = tk.Frame(form)
        buttons.grid(row=2, column=0, columnspan=2, pady=(10, 0))

        def save():
            contact = entries["Contact"].get()
            options = entries["Delivery Options"].get()
            if is_edit:
                saved = _run_with_validation(
                    dialog,
                    lambda: self.repo.update_courier(courier[0], contact, options),
                )
            else:
                saved = _run_with_validation(
                    dialog,
                    lambda: self.repo.add_courier(contact, options),
                )
            if saved:
                self.load()
                dialog.destroy()

        tk.Button(buttons, text="Save", command=save).pack(side="left", padx=4)
        tk.Button(buttons, text="Cancel", command=dialog.destroy).pack(side="left", padx=4)


class StaffManageFrame(tk.Frame):
    def __init__(self, parent, repo: StaffRepository, on_back=None):
        super().__init__(parent)
        self.repo = repo
        self.staff_rows = []

        search_bar = tk.Frame(self)
        search_bar.pack(fill="x", padx=10, pady=(10, 4))
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(search_bar, textvariable=self.search_var)
        search_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        search_entry.bind("<Return>", lambda _event: self._apply_search())
        tk.Button(search_bar, text="Search", command=self._apply_search).pack(side="left", padx=3)
        tk.Button(search_bar, text="Clear", command=self._clear_search).pack(side="left", padx=3)

        cols = ("ID", "Name", "Username", "Role")
        table, self.tree = _create_table(self, cols)
        table.pack(fill="both", expand=True, padx=10, pady=6)

        bar = tk.Frame(self)
        controls = [
            tk.Button(bar, text="Add Account", command=self._add),
            tk.Button(bar, text="Update", command=self._update),
            tk.Button(bar, text="Delete", command=self._delete),
        ]
        if on_back:
            controls.append(tk.Button(bar, text="Back", command=on_back))
        bar.pack(fill="x", pady=6)
        _pack_responsive(bar, controls)
        self.load()

    def load(self):
        self.staff_rows = self.repo.get_all_staff()
        self._apply_search()

    def _apply_search(self):
        query = self.search_var.get().strip().casefold()
        self.tree.delete(*self.tree.get_children())
        for row in self.staff_rows:
            searchable_text = " ".join(str(value) for value in row).casefold()
            if query in searchable_text:
                self.tree.insert("", "end", values=row)

    def _clear_search(self):
        self.search_var.set("")
        self._apply_search()

    def _add(self):
        self._open_account_dialog()

    def _update(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Select an account", "Select an account to update.", parent=self)
            return
        self._open_account_dialog(self.tree.item(selection[0])["values"])

    def _delete(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Select an account", "Select an account to delete.", parent=self)
            return
        account_id = self.tree.item(selection[0])["values"][0]
        if messagebox.askyesno("Confirm", f"Delete staff account #{account_id}?", parent=self):
            self.repo.delete_staff(account_id)
            self.load()

    def _open_account_dialog(self, account=None):
        is_edit = account is not None
        dialog = tk.Toplevel(self)
        dialog.title("Update Staff Account" if is_edit else "Add Staff Account")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        form = tk.Frame(dialog, padx=12, pady=12)
        form.pack(fill="both", expand=True)
        form.grid_columnconfigure(1, weight=1)
        entries = {}
        values = {
            "Name": (account[1] or "") if is_edit else "",
            "Username": (account[2] or "") if is_edit else "",
            "Password": "",
            "Role": (account[3] or "") if is_edit else "",
        }
        for row, field in enumerate(("Name", "Username", "Password", "Role")):
            label = "Password (leave blank to keep current)" if is_edit and field == "Password" else field
            tk.Label(form, text=f"{label}:").grid(row=row, column=0, sticky="e", padx=5, pady=3)
            if field == "Role":
                entry = ttk.Combobox(form, values=STAFF_ROLES, state="readonly")
            else:
                entry = tk.Entry(form, show="*" if field == "Password" else "")
            entry.grid(row=row, column=1, sticky="ew", padx=5, pady=3)
            if field == "Role":
                entry.set(values[field] if values[field] in STAFF_ROLES else "")
            else:
                entry.insert(0, values[field])
            entries[field] = entry

        password_hint = (
            "Leave password blank to keep it; a new password must be at least 6 characters."
            if is_edit
            else "Password must be at least 6 characters."
        )
        tk.Label(
            form,
            text=(
                f"{password_hint}"
            ),
            justify="left",
            wraplength=420,
        ).grid(row=4, column=0, columnspan=2, sticky="w", padx=5, pady=(8, 2))

        buttons = tk.Frame(form)
        buttons.grid(row=5, column=0, columnspan=2, pady=(10, 0))

        def save():
            name, username = entries["Name"].get(), entries["Username"].get()
            password, role = entries["Password"].get(), entries["Role"].get()
            if is_edit:
                saved = _run_with_validation(
                    dialog,
                    lambda: self.repo.update_staff(account[0], name, username, role, password),
                )
            else:
                saved = _run_with_validation(
                    dialog,
                    lambda: self.repo.add_staff(name, username, password, role),
                )
            if saved:
                self.load()
                dialog.destroy()

        tk.Button(buttons, text="Save", command=save).pack(side="left", padx=4)
        tk.Button(buttons, text="Cancel", command=dialog.destroy).pack(side="left", padx=4)


class ReportFrame(tk.Frame):
    def __init__(self, parent, repo: ReportRepository, on_back=None):
        super().__init__(parent)
        self.repo = repo

        self.lbl_summary = tk.Label(self, font=("Arial", 11, "bold"), wraplength=900)
        self.lbl_summary.pack(fill="x", padx=10, pady=8)
        self.lbl_summary.bind(
            "<Configure>",
            lambda event: self.lbl_summary.config(wraplength=max(100, event.width - 20)),
        )

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=4)
        self.tree_status = self._make_table(nb, "Orders by Status", ("Status", "Orders", "Total (Rp)"))
        self.tree_menu = self._make_table(nb, "Top Menu Items", ("Menu Item", "Qty Sold", "Sales (Rp)"))

        btns = tk.Frame(self)
        controls = [tk.Button(btns, text="Refresh", command=self.load_data)]
        if on_back:
            controls.append(tk.Button(btns, text="Back", command=on_back))
        btns.pack(fill="x", pady=8)
        _pack_responsive(btns, controls, padx=5)
        self.load_data()

    def _make_table(self, nb, title, cols):
        tab = tk.Frame(nb)
        nb.add(tab, text=title)
        container, tree = _create_table(tab, cols, {column: 150 for column in cols})
        container.pack(fill="both", expand=True)
        return tree

    def load_data(self):
        total_ord, total_rev, total_tax = self.repo.get_overall_summary()
        self.lbl_summary.config(text=f"Total Orders: {total_ord} | Revenue: Rp {total_rev:,.0f} | Tax: Rp {total_tax:,.0f}")
        for tree, rows in ((self.tree_status, self.repo.get_orders_by_status()),
                           (self.tree_menu, self.repo.get_top_menu_items())):
            tree.delete(*tree.get_children())
            for r in rows:
                tree.insert("", "end", values=r)


class StaffHomeFrame(tk.Frame):
    def __init__(self, parent, conn, on_logout=None):
        super().__init__(parent)
        self.staff_repo = StaffRepository(conn)
        self.report_repo = ReportRepository(conn)
        self.on_logout = on_logout
        self.current = None
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=4)

        self.sidebar = tk.Frame(self, padx=10, pady=10)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.content_panel = tk.Frame(self, padx=10, pady=10)
        self.content_panel.grid(row=0, column=1, sticky="nsew")

        tk.Label(self.sidebar, text="Staff Menu", font=("Arial", 16, "bold")).pack(pady=(5, 15))
        self.navigation_buttons = []
        self._add_navigation_button(
            "Order Management",
            lambda: self._switch(OrderManageFrame(self.content_panel, self.staff_repo, self.show_home)),
        )
        self._add_navigation_button(
            "Manage Couriers",
            lambda: self._switch(CourierManageFrame(self.content_panel, self.staff_repo, self.show_home)),
        )
        self._add_navigation_button(
            "Manage Staff Accounts",
            lambda: self._switch(StaffManageFrame(self.content_panel, self.staff_repo, self.show_home)),
        )
        self._add_navigation_button(
            "Aggregation Report",
            lambda: self._switch(ReportFrame(self.content_panel, self.report_repo, self.show_home)),
        )
        tk.Frame(self.sidebar).pack(fill="both", expand=True)
        self._add_navigation_button(
            "Logout",
            self.on_logout or self.winfo_toplevel().destroy,
        )
        self.show_home()

    def _add_navigation_button(self, text, command):
        button = tk.Button(
            self.sidebar,
            text=text,
            command=command,
            wraplength=180,
        )
        button.pack(fill="x", pady=4)
        self.navigation_buttons.append(button)

    def _switch(self, frame):
        if self.current:
            self.current.destroy()
        self.current = frame
        self.current.pack(fill="both", expand=True)

    def show_home(self):
        welcome = tk.Frame(self.content_panel)
        tk.Label(welcome, text="Staff Portal", font=("Arial", 20, "bold")).pack(pady=(30, 10))
        tk.Label(
            welcome,
            text="Choose a section from the navigation panel.",
            wraplength=700,
        ).pack()
        self._switch(welcome)