import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from cart import Cart, CartError, TAX_RATE
from image_utils import load_photo, PIL_AVAILABLE, import_image
from user import Staff
from menu import MenuRepository, RepositoryError, format_rupiah, MenuItem, PackageItem

try:
    from base_frame import BaseFrame          # Person 1's class
except ImportError:                           # fallback so this file runs alone
    class BaseFrame(tk.Frame):
        def __init__(self, parent, app):
            super().__init__(parent)
            self.app = app


# ======================================================================
# menu_frame.py
# ======================================================================

def is_staff(app) -> bool:
    user = getattr(app, "current_user", None)
    if user is None:
        return False
    if isinstance(user, Staff):
        return True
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
            user = self.app.current_user
            if user.can("manage_menu") or user.can("toggle_availability"):
                label = "Manage Menu" if user.can("manage_menu") else "Menu Availability"
                ttk.Button(self, text=label, command=self.open_manage).grid(
                    row=0, column=1, sticky="e", padx=10, pady=(10, 0))
        else:
            nav = ttk.Frame(self)
            nav.grid(row=0, column=1, sticky="e", padx=10, pady=(10, 0))
            ttk.Button(nav, text="My Addresses", command=lambda: self.app.show("address")).pack(side="left", padx=3)
            ttk.Button(nav, text="My Orders", command=lambda: self.app.show("order_status")).pack(side="left", padx=3)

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
        self.app.show("checkout")

    # ------------------------------------------------------------------ staff
    def open_manage(self):
        win = tk.Toplevel(self)
        win.title("Manage Menu")
        win.geometry("900x560")
        # managers get full CRUD; workers may only switch is_available
        availability_only = not self.app.current_user.can("manage_menu")
        MenuManageFrame(win, self.app, on_change=self.refresh,
                        availability_only=availability_only).pack(fill="both", expand=True)


# ======================================================================
# menu_manage_frame.py - MenuManageFrame: staff CRUD screen for Menu_Item and Package_Item.
# ======================================================================

def parse_price(text):
    cleaned = text.strip().replace(".", "").replace(",", "")
    if not cleaned.isdigit():
        raise ValueError("Price must be a whole number (e.g. 25000).")
    return int(cleaned)


class MenuManageFrame(BaseFrame):
    def __init__(self, parent, app, on_change=None, availability_only=False):
        super().__init__(parent, app)
        self.repo = MenuRepository(app.db)
        self.on_change = on_change
        self.availability_only = availability_only      # worker mode: only 'Available' can change
        self._items, self._packages = [], []
        self._sel_item_id = None
        self._sel_pkg_id = None

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.tab_items = ttk.Frame(nb)
        self.tab_pkgs = ttk.Frame(nb)
        nb.add(self.tab_items, text="Menu Items")
        nb.add(self.tab_pkgs, text="Packages")
        self._build_items_tab()
        self._build_packages_tab()
        if self.availability_only:
            self._lock_to_availability(self.tab_items)
            self._lock_to_availability(self.tab_pkgs)
        self.reload()

    # ------------------------------------------------------------------ helpers
    def _error(self, msg):
        messagebox.showerror("Error", msg, parent=self)

    def _changed(self):
        self.reload()
        if self.on_change:
            self.on_change()

    def _lock_to_availability(self, widget):
        """Worker mode: disable every field and the New/Delete/Browse buttons; keep Save and 'Available'."""
        for child in widget.winfo_children():
            text = str(child.cget("text")) if "text" in child.keys() else ""
            if isinstance(child, ttk.Entry) or text in ("New", "Delete", "Browse...", "Favourite food"):
                child.configure(state="disabled")
            elif text == "Save":
                child.configure(text="Save availability")
            self._lock_to_availability(child)

    def _tree(self, parent, cols, heads, widths):
        tree = ttk.Treeview(parent, columns=cols, show="headings", selectmode="browse")
        for c, h, w in zip(cols, heads, widths):
            tree.heading(c, text=h)
            tree.column(c, width=w, anchor="e" if c == "price" else "w")
        sb = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        return tree

    # ------------------------------------------------------------------ items tab
    def _build_items_tab(self):
        left = ttk.Frame(self.tab_items)
        left.pack(side="left", fill="both", expand=True, padx=8, pady=8)
        self.item_tree = self._tree(left, ("name", "category", "price", "avail"),
                                    ("Name", "Category", "Price", "Available"), (180, 100, 90, 70))
        self.item_tree.bind("<<TreeviewSelect>>", self._on_item_select)

        form = ttk.Frame(self.tab_items)
        form.pack(side="left", fill="y", padx=8, pady=8)
        self.i_name, self.i_price = tk.StringVar(), tk.StringVar()
        self.i_cat, self.i_image = tk.StringVar(), tk.StringVar()
        self.i_avail, self.i_fav = tk.BooleanVar(value=True), tk.BooleanVar(value=False)
        rows = (("Name *", self.i_name), ("Price (Rp) *", self.i_price),
                ("Category", self.i_cat), ("Image path", self.i_image))
        for r, (label, var) in enumerate(rows):
            ttk.Label(form, text=label).grid(row=r, column=0, sticky="w", pady=3)
            ttk.Entry(form, textvariable=var, width=30).grid(row=r, column=1, pady=3)
        ttk.Label(form, text="Description").grid(row=4, column=0, sticky="nw", pady=3)
        self.i_desc = tk.Text(form, width=30, height=5)
        self.i_desc.grid(row=4, column=1, pady=3)
        ttk.Checkbutton(form, text="Available", variable=self.i_avail).grid(row=5, column=1, sticky="w")
        ttk.Checkbutton(form, text="Favourite food", variable=self.i_fav).grid(row=6, column=1, sticky="w")
        b = ttk.Frame(form)
        b.grid(row=7, column=0, columnspan=2, pady=10)
        ttk.Button(b, text="New", command=self._new_item).pack(side="left", padx=3)
        ttk.Button(b, text="Save", command=self._save_item).pack(side="left", padx=3)
        ttk.Button(b, text="Delete", command=self._delete_item).pack(side="left", padx=3)

        ttk.Button(form, text="Browse...", command=self._browse_image).grid(row=3, column=2, padx=4)
        self.i_preview = ttk.Label(form, text="(no image)", anchor="center")
        self.i_preview.grid(row=8, column=0, columnspan=2, pady=4)
        self._preview_photo = None
        self.i_image.trace_add("write", lambda *_: self._update_preview())

    def _browse_image(self):
        path = filedialog.askopenfilename(
            parent=self, title="Choose an image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.gif *.webp"), ("All files", "*.*")])
        if not path:
            return
        try:
            self.i_image.set(import_image(path))   # copies into images/ and stores the relative path
        except OSError as e:
            self._error(f"Could not copy the image: {e}")

    def _update_preview(self):
        photo = load_photo(self.i_image.get().strip(), (120, 120))
        self._preview_photo = photo               # keep a reference!
        if photo:
            self.i_preview.config(image=photo, text="")
        else:
            self.i_preview.config(image="", text="(no image)" if PIL_AVAILABLE else "(pip install pillow)")

    def _new_item(self):
        if self.availability_only:
            return
        self._sel_item_id = None
        self.item_tree.selection_remove(self.item_tree.selection())
        self.i_name.set(""); self.i_price.set(""); self.i_cat.set(""); self.i_image.set("")
        self.i_desc.delete("1.0", "end")
        self.i_avail.set(True); self.i_fav.set(False)

    def _on_item_select(self, _e=None):
        sel = self.item_tree.selection()
        if not sel:
            return
        m = next(i for i in self._items if str(i.id) == sel[0])
        self._sel_item_id = m.id
        self.i_name.set(m.name); self.i_price.set(str(int(m.price)))
        self.i_cat.set(m.category or ""); self.i_image.set(m.image or "")
        self.i_desc.delete("1.0", "end"); self.i_desc.insert("1.0", m.description or "")
        self.i_avail.set(m.is_available); self.i_fav.set(m.is_fav_food)

    def _save_item(self):
        if self.availability_only:
            if self._sel_item_id is None:
                return self._error("Select an item first.")
            try:
                self.repo.set_item_available(self._sel_item_id, self.i_avail.get())
            except RepositoryError as e:
                return self._error(str(e))
            keep = self._sel_item_id
            self._changed()
            return self._select_item(keep)
        name = self.i_name.get().strip()
        if not name:
            return self._error("Name is required.")
        try:
            price = parse_price(self.i_price.get())
        except ValueError as e:
            return self._error(str(e))
        item = MenuItem(id=self._sel_item_id, name=name, price=price,
                        description=self.i_desc.get("1.0", "end").strip() or None,
                        image=self.i_image.get().strip() or None,
                        category=self.i_cat.get().strip() or None,
                        is_available=self.i_avail.get(), is_fav_food=self.i_fav.get())
        try:
            if item.id is None:
                self.repo.create_menu_item(item)
            else:
                self.repo.update_menu_item(item)
        except RepositoryError as e:
            return self._error(str(e))
        self._changed()
        self._select_item(item.id)

    def _delete_item(self):
        if self.availability_only:
            return
        if self._sel_item_id is None:
            return self._error("Select an item first.")
        if not messagebox.askyesno("Delete", "Delete this menu item?", parent=self):
            return
        try:
            self.repo.delete_menu_item(self._sel_item_id)
        except RepositoryError as e:
            return self._error(str(e))
        self._new_item()
        self._changed()

    def _select_item(self, item_id):
        iid = str(item_id)
        if self.item_tree.exists(iid):
            self.item_tree.selection_set(iid)

    # ------------------------------------------------------------------ packages tab
    def _build_packages_tab(self):
        left = ttk.Frame(self.tab_pkgs)
        left.pack(side="left", fill="both", expand=True, padx=8, pady=8)
        self.pkg_tree = self._tree(left, ("name", "price", "avail"),
                                   ("Package", "Price", "Available"), (200, 100, 70))
        self.pkg_tree.bind("<<TreeviewSelect>>", self._on_pkg_select)

        form = ttk.Frame(self.tab_pkgs)
        form.pack(side="left", fill="y", padx=8, pady=8)
        self.p_name, self.p_price = tk.StringVar(), tk.StringVar()
        self.p_avail = tk.BooleanVar(value=True)
        ttk.Label(form, text="Name *").grid(row=0, column=0, sticky="w", pady=3)
        ttk.Entry(form, textvariable=self.p_name, width=30).grid(row=0, column=1, pady=3)
        ttk.Label(form, text="Price (Rp) *").grid(row=1, column=0, sticky="w", pady=3)
        ttk.Entry(form, textvariable=self.p_price, width=30).grid(row=1, column=1, pady=3)
        ttk.Label(form, text="Description").grid(row=2, column=0, sticky="nw", pady=3)
        self.p_desc = tk.Text(form, width=30, height=3)
        self.p_desc.grid(row=2, column=1, pady=3)
        ttk.Label(form, text="Includes\n(ctrl+click\nto multi-select)").grid(row=3, column=0, sticky="nw", pady=3)
        self.p_list = tk.Listbox(form, selectmode="multiple", exportselection=False,
                                 width=30, height=8)
        self.p_list.grid(row=3, column=1, pady=3)
        ttk.Checkbutton(form, text="Available", variable=self.p_avail).grid(row=4, column=1, sticky="w")
        b = ttk.Frame(form)
        b.grid(row=5, column=0, columnspan=2, pady=10)
        ttk.Button(b, text="New", command=self._new_pkg).pack(side="left", padx=3)
        ttk.Button(b, text="Save", command=self._save_pkg).pack(side="left", padx=3)
        ttk.Button(b, text="Delete", command=self._delete_pkg).pack(side="left", padx=3)

    def _new_pkg(self):
        if self.availability_only:
            return
        self._sel_pkg_id = None
        self.pkg_tree.selection_remove(self.pkg_tree.selection())
        self.p_name.set(""); self.p_price.set("")
        self.p_desc.delete("1.0", "end")
        self.p_list.selection_clear(0, "end")
        self.p_avail.set(True)

    def _on_pkg_select(self, _e=None):
        sel = self.pkg_tree.selection()
        if not sel:
            return
        p = next(x for x in self._packages if str(x.id) == sel[0])
        self._sel_pkg_id = p.id
        self.p_name.set(p.name); self.p_price.set(str(int(p.price)))
        self.p_desc.delete("1.0", "end"); self.p_desc.insert("1.0", p.description or "")
        self.p_avail.set(p.is_available)
        self.p_list.selection_clear(0, "end")
        included = {i.id for i in p.items}
        for idx, m in enumerate(self._items):
            if m.id in included:
                self.p_list.selection_set(idx)

    def _save_pkg(self):
        if self.availability_only:
            if self._sel_pkg_id is None:
                return self._error("Select a package first.")
            try:
                self.repo.set_package_available(self._sel_pkg_id, self.p_avail.get())
            except RepositoryError as e:
                return self._error(str(e))
            keep = self._sel_pkg_id
            self._changed()
            if self.pkg_tree.exists(str(keep)):
                self.pkg_tree.selection_set(str(keep))
            return
        name = self.p_name.get().strip()
        if not name:
            return self._error("Name is required.")
        try:
            price = parse_price(self.p_price.get())
        except ValueError as e:
            return self._error(str(e))
        item_ids = [self._items[i].id for i in self.p_list.curselection()]
        if not item_ids:
            return self._error("A package must include at least one menu item.")
        pkg = PackageItem(id=self._sel_pkg_id, name=name, price=price,
                          description=self.p_desc.get("1.0", "end").strip() or None,
                          is_available=self.p_avail.get())
        try:
            if pkg.id is None:
                self.repo.create_package(pkg, item_ids)
            else:
                self.repo.update_package(pkg, item_ids)
        except RepositoryError as e:
            return self._error(str(e))
        self._changed()
        if self.pkg_tree.exists(str(pkg.id)):
            self.pkg_tree.selection_set(str(pkg.id))

    def _delete_pkg(self):
        if self.availability_only:
            return
        if self._sel_pkg_id is None:
            return self._error("Select a package first.")
        if not messagebox.askyesno("Delete", "Delete this package?", parent=self):
            return
        try:
            self.repo.delete_package(self._sel_pkg_id)
        except RepositoryError as e:
            return self._error(str(e))
        self._new_pkg()
        self._changed()

    # ------------------------------------------------------------------ load
    def reload(self):
        try:
            self._items = self.repo.get_menu_items()
            self._packages = self.repo.get_packages()
        except RepositoryError as e:
            return self._error(str(e))
        self.item_tree.delete(*self.item_tree.get_children())
        for m in self._items:
            self.item_tree.insert("", "end", iid=str(m.id), values=(
                m.name, m.category or "", format_rupiah(m.price), "Yes" if m.is_available else "No"))
        self.pkg_tree.delete(*self.pkg_tree.get_children())
        for p in self._packages:
            self.pkg_tree.insert("", "end", iid=str(p.id), values=(
                p.name, format_rupiah(p.price), "Yes" if p.is_available else "No"))
        self.p_list.delete(0, "end")
        for m in self._items:
            self.p_list.insert("end", m.name)
