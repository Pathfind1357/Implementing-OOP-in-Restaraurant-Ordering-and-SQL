"""MenuFrame: browse menu items / packages, add to cart, view cart.

Expected from Person 1's App object:  app.db, app.current_user (optional),
app.show_frame(name) (optional). The cart is stored on app.cart so the
checkout screen can read the same Cart."""
import tkinter as tk
from tkinter import ttk, messagebox

try:
    from base_frame import BaseFrame          # Person 1's class
except ImportError:                           # fallback so this file runs alone
    class BaseFrame(tk.Frame):
        def __init__(self, parent, app):
            super().__init__(parent)
            self.app = app

from cart import Cart, CartError, TAX_RATE
from image_utils import load_photo, PIL_AVAILABLE
from menu_repository import MenuRepository, RepositoryError
from orderable import format_rupiah


def is_staff(app) -> bool:
    user = getattr(app, "current_user", None)
    if user is None:
        return False
    if isinstance(user, dict):
        return user.get("user_type") == "staff"
    return getattr(user, "user_type", None) == "staff"


class MenuFrame(BaseFrame):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.repo = MenuRepository(app.db)
        if getattr(app, "cart", None) is None:
            app.cart = Cart()
        self.cart = app.cart
        self._menu_items, self._packages = [], []
        self._menu_map, self._pkg_map, self._cart_map = {}, {}, {}
        self._build_ui()
        self.refresh()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(1, weight=1)

        ttk.Label(self, text="Menu", font=("Segoe UI", 16, "bold")).grid(
            row=0, column=0, sticky="w", padx=10, pady=(10, 0))
        if is_staff(self.app):
            ttk.Button(self, text="Manage Menu", command=self.open_manage).grid(
                row=0, column=1, sticky="e", padx=10, pady=(10, 0))

        # --- left: catalog
        left = ttk.Frame(self)
        left.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        left.columnconfigure(1, weight=1)
        left.rowconfigure(1, weight=1)

        filt = ttk.Frame(left)
        filt.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        filt.columnconfigure(1, weight=1)
        ttk.Label(filt, text="Search:").grid(row=0, column=0)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._render_catalog())
        ttk.Entry(filt, textvariable=self.search_var).grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Label(filt, text="Category:").grid(row=0, column=2)
        self.category_var = tk.StringVar(value="All")
        self.category_cb = ttk.Combobox(filt, textvariable=self.category_var,
                                        state="readonly", width=16, values=["All"])
        self.category_cb.grid(row=0, column=3, padx=6)
        self.category_cb.bind("<<ComboboxSelected>>", lambda e: self._render_catalog())

        self.notebook = ttk.Notebook(left)
        self.notebook.grid(row=1, column=0, columnspan=2, sticky="nsew")
        self.menu_tree = self._make_tree(
            ("name", "category", "price", "fav"),
            ("Name", "Category", "Price", "Fav"), (200, 100, 100, 40))
        self.pkg_tree = self._make_tree(
            ("name", "price", "contents"),
            ("Package", "Price", "Contains"), (160, 100, 220))
        self.notebook.add(self.menu_tree.master, text="Menu")
        self.notebook.add(self.pkg_tree.master, text="Packages")
        for t in (self.menu_tree, self.pkg_tree):
            t.bind("<Double-1>", lambda e: self.add_to_cart())

        info = ttk.Frame(left, height=150)          # fixed height so the layout doesn't jump
        info.grid(row=2, column=0, columnspan=2, sticky="ew", pady=4)
        info.grid_propagate(False)
        info.columnconfigure(1, weight=1)
        self.image_label = ttk.Label(info, text="", width=18, anchor="center")
        self.image_label.grid(row=0, column=0, padx=(0, 10), sticky="n")
        self.desc_label = ttk.Label(info, text="", wraplength=300, foreground="#555", justify="left")
        self.desc_label.grid(row=0, column=1, sticky="nw")
        self._photo = None
        self.menu_tree.bind("<<TreeviewSelect>>", self._show_description)
        self.pkg_tree.bind("<<TreeviewSelect>>", self._show_description)
        self.notebook.bind("<<NotebookTabChanged>>", self._show_description)

        add = ttk.Frame(left)
        add.grid(row=3, column=0, columnspan=2, sticky="ew")
        add.columnconfigure(3, weight=1)
        ttk.Label(add, text="Qty:").grid(row=0, column=0)
        self.qty_var = tk.StringVar(value="1")
        ttk.Spinbox(add, from_=1, to=99, width=4, textvariable=self.qty_var).grid(
            row=0, column=1, padx=6)
        ttk.Label(add, text="Notes:").grid(row=0, column=2)
        self.notes_var = tk.StringVar()
        ttk.Entry(add, textvariable=self.notes_var).grid(row=0, column=3, sticky="ew", padx=6)
        ttk.Button(add, text="Add to Cart", command=self.add_to_cart).grid(row=0, column=4)

        # --- right: cart
        right = ttk.LabelFrame(self, text="Your Cart")
        right.grid(row=1, column=1, sticky="nsew", padx=(0, 10), pady=10)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)

        wrap = ttk.Frame(right)
        wrap.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        wrap.columnconfigure(0, weight=1)
        wrap.rowconfigure(0, weight=1)
        self.cart_tree = ttk.Treeview(wrap, columns=("name", "qty", "price", "sub"),
                                      show="headings", selectmode="browse", height=10)
        for col, text, w in (("name", "Item", 150), ("qty", "Qty", 40),
                             ("price", "Price", 80), ("sub", "Subtotal", 90)):
            self.cart_tree.heading(col, text=text)
            self.cart_tree.column(col, width=w, anchor="w" if col == "name" else "e")
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.cart_tree.yview)
        self.cart_tree.configure(yscrollcommand=sb.set)
        self.cart_tree.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")

        btns = ttk.Frame(right)
        btns.grid(row=1, column=0, sticky="ew", padx=6)
        for text, cmd in (("+", lambda: self._change_qty(1)), ("−", lambda: self._change_qty(-1)),
                          ("Remove", self._remove_selected), ("Clear", self._clear_cart)):
            ttk.Button(btns, text=text, command=cmd, width=7).pack(side="left", padx=2, pady=4)

        self.totals_label = ttk.Label(right, text="", justify="right")
        self.totals_label.grid(row=2, column=0, sticky="e", padx=8, pady=4)
        ttk.Button(right, text="Checkout", command=self.checkout).grid(
            row=3, column=0, sticky="ew", padx=6, pady=(0, 8))

    def _make_tree(self, cols, headings, widths):
        holder = ttk.Frame(self)           # re-parented by notebook.add()
        tree = ttk.Treeview(holder, columns=cols, show="headings", selectmode="browse")
        for c, h, w in zip(cols, headings, widths):
            tree.heading(c, text=h)
            tree.column(c, width=w, anchor="e" if c == "price" else "w")
        sb = ttk.Scrollbar(holder, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        holder.columnconfigure(0, weight=1)
        holder.rowconfigure(0, weight=1)
        tree.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")
        return tree

    # ------------------------------------------------------------------ data
    def refresh(self):
        """Reload from the database (call this whenever the frame is shown)."""
        try:
            self._menu_items = self.repo.get_menu_items(only_available=True)
            self._packages = self.repo.get_packages(only_available=True)
            cats = self.repo.get_categories()
        except RepositoryError as e:
            messagebox.showerror("Database error", str(e), parent=self)
            return
        self.category_cb["values"] = ["All"] + cats
        if self.category_var.get() not in self.category_cb["values"]:
            self.category_var.set("All")
        self._render_catalog()
        self._render_cart()

    on_show = refresh      # alias in case Person 1's App calls on_show()

    def _render_catalog(self):
        text = self.search_var.get().strip().lower()
        cat = self.category_var.get()
        self.menu_tree.delete(*self.menu_tree.get_children())
        self.pkg_tree.delete(*self.pkg_tree.get_children())
        self._menu_map, self._pkg_map = {}, {}
        for m in self._menu_items:
            if cat != "All" and m.category != cat:
                continue
            if text and text not in m.name.lower() and text not in (m.description or "").lower():
                continue
            iid = str(m.id)
            self._menu_map[iid] = m
            self.menu_tree.insert("", "end", iid=iid, values=(
                m.name, m.category or "", m.price_text, "★" if m.is_fav_food else ""))
        for p in self._packages:
            if text and text not in p.name.lower() and text not in p.contents_text.lower():
                continue
            iid = str(p.id)
            self._pkg_map[iid] = p
            self.pkg_tree.insert("", "end", iid=iid, values=(p.name, p.price_text, p.contents_text))
        self._show_description()

    def _show_description(self, *_):
        o = self._selected_orderable()
        self.desc_label.config(text=(o.description or "") if o else "")
        photo = load_photo(getattr(o, "image", None), (140, 140)) if o else None
        self._photo = photo                       # keep a reference!
        if photo:
            self.image_label.config(image=photo, text="")
        else:
            hint = "" if o is None else ("(no image)" if PIL_AVAILABLE else "(pip install pillow)")
            self.image_label.config(image="", text=hint)

    def _selected_orderable(self):
        if self.notebook.index(self.notebook.select()) == 0:
            tree, mapping = self.menu_tree, self._menu_map
        else:
            tree, mapping = self.pkg_tree, self._pkg_map
        sel = tree.selection()
        return mapping.get(sel[0]) if sel else None

    # ------------------------------------------------------------------ cart actions
    def add_to_cart(self):
        o = self._selected_orderable()
        if o is None:
            messagebox.showinfo("Cart", "Pick an item first.", parent=self)
            return
        try:
            qty = int(self.qty_var.get())
            self.cart.add(o, qty, self.notes_var.get().strip())
        except ValueError:
            messagebox.showwarning("Cart", "Quantity must be a whole number.", parent=self)
            return
        except CartError as e:
            messagebox.showwarning("Cart", str(e), parent=self)
            return
        self.qty_var.set("1")
        self.notes_var.set("")
        self._render_cart()

    def _selected_cart_key(self):
        sel = self.cart_tree.selection()
        return self._cart_map.get(sel[0]) if sel else None

    def _change_qty(self, delta):
        key = self._selected_cart_key()
        if key is None:
            return
        self.cart.set_quantity(key, self.cart.get(key).quantity + delta)
        self._render_cart(reselect=key)

    def _remove_selected(self):
        key = self._selected_cart_key()
        if key is not None:
            self.cart.remove(key)
            self._render_cart()

    def _clear_cart(self):
        if not self.cart.is_empty and messagebox.askyesno("Cart", "Clear the whole cart?", parent=self):
            self.cart.clear()
            self._render_cart()

    def _render_cart(self, reselect=None):
        self.cart_tree.delete(*self.cart_tree.get_children())
        self._cart_map = {}
        for ci in self.cart.items:
            iid = f"{ci.key[0]}:{ci.key[1]}"
            self._cart_map[iid] = ci.key
            name = ci.orderable.name + (f"  ({ci.notes})" if ci.notes else "")
            self.cart_tree.insert("", "end", iid=iid, values=(
                name, ci.quantity, format_rupiah(ci.unit_price), format_rupiah(ci.subtotal)))
            if reselect == ci.key:
                self.cart_tree.selection_set(iid)
        pct = int(TAX_RATE * 100)
        self.totals_label.config(text=(
            f"Subtotal: {format_rupiah(self.cart.sub_total)}\n"
            f"Tax ({pct}%): {format_rupiah(self.cart.tax())}\n"
            f"Total: {format_rupiah(self.cart.total())}"))

    def checkout(self):
        if self.cart.is_empty:
            messagebox.showinfo("Checkout", "Your cart is empty.", parent=self)
            return
        show = getattr(self.app, "show_frame", None)
        if callable(show):
            try:
                show("CheckoutFrame")      # Person 3's screen; adjust name/mechanism to your App
                return
            except Exception as e:
                messagebox.showinfo("Checkout", f"CheckoutFrame isn't connected yet.\n({e})", parent=self)
                return
        messagebox.showinfo("Checkout", "CheckoutFrame isn't connected yet.", parent=self)

    # ------------------------------------------------------------------ staff
    def open_manage(self):
        from menu_manage_frame import MenuManageFrame
        win = tk.Toplevel(self)
        win.title("Manage Menu")
        win.geometry("900x560")
        MenuManageFrame(win, self.app, on_change=self.refresh).pack(fill="both", expand=True)
