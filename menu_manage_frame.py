"""MenuManageFrame: staff CRUD screen for Menu_Item and Package_Item."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

try:
    from base_frame import BaseFrame
except ImportError:
    class BaseFrame(tk.Frame):
        def __init__(self, parent, app):
            super().__init__(parent)
            self.app = app

from menu_item import MenuItem
from menu_repository import MenuRepository, RepositoryError
from package_item import PackageItem
from orderable import format_rupiah
from image_utils import load_photo, import_image, PIL_AVAILABLE


def parse_price(text):
    cleaned = text.strip().replace(".", "").replace(",", "")
    if not cleaned.isdigit():
        raise ValueError("Price must be a whole number (e.g. 25000).")
    return int(cleaned)


class MenuManageFrame(BaseFrame):
    def __init__(self, parent, app, on_change=None):
        super().__init__(parent, app)
        self.repo = MenuRepository(app.db)
        self.on_change = on_change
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
        self.reload()

    # ------------------------------------------------------------------ helpers
    def _error(self, msg):
        messagebox.showerror("Error", msg, parent=self)

    def _changed(self):
        self.reload()
        if self.on_change:
            self.on_change()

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
