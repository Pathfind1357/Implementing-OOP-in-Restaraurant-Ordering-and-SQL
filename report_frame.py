import tkinter as tk
from tkinter import ttk, messagebox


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