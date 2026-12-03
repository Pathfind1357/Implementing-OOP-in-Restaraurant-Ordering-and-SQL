"""Helpers for menu item images.

The database (Menu_Item.image) only stores a RELATIVE path such as
'images/nasi_goreng.jpg'. The picture files live in the 'images' folder next
to the .py files, so every teammate needs that folder too (commit it to GitHub).
Needs Pillow:  pip install pillow"""
import os
import shutil
import time

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    Image = None
    PIL_AVAILABLE = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGES_DIR = os.path.join(BASE_DIR, "images")


def resolve(path):
    """Relative/absolute path -> full path if the file exists, else None."""
    if not path:
        return None
    full = path if os.path.isabs(path) else os.path.join(BASE_DIR, path)
    return full if os.path.isfile(full) else None


def load_image(path, size=(160, 160)):
    """PIL image shrunk to fit inside `size`, or None if missing/unreadable."""
    if not PIL_AVAILABLE:
        return None
    full = resolve(path)
    if full is None:
        return None
    try:
        img = Image.open(full).convert("RGB")
    except Exception:
        return None
    img.thumbnail(size)
    return img


def load_photo(path, size=(160, 160)):
    """Tkinter-ready image (keep a reference to it, or it disappears!)."""
    img = load_image(path, size)
    if img is None:
        return None
    from PIL import ImageTk          # imported here so non-GUI code/tests don't need Tk
    return ImageTk.PhotoImage(img)


def import_image(src_path):
    """Copy a chosen file into images/ and return the path to store in the DB."""
    os.makedirs(IMAGES_DIR, exist_ok=True)
    src = os.path.abspath(src_path)
    name = os.path.basename(src)
    dest = os.path.join(IMAGES_DIR, name)
    if os.path.abspath(dest) != src:
        if os.path.exists(dest):                      # same name, different file
            stem, ext = os.path.splitext(name)
            dest = os.path.join(IMAGES_DIR, f"{stem}_{int(time.time())}{ext}")
        shutil.copy2(src, dest)
    return "images/" + os.path.basename(dest)
