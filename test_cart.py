# Restaurant Ordering (OOP + SQL)

Run: `python main.py`   |   Cart test: `python test_cart.py`
Database: run `sql/Restaurant Ordering Database v2.sql`, then `sql/dummy_data.sql`.

| File | Owner | Contains |
|---|---|---|
| main.py, database.py, app.py, user.py | P1 | start-up, Database, App + login/register, User classes + UserRepository |
| menu.py, cart.py, ui_menu.py | P2 | Orderable, MenuItem, PackageItem, MenuRepository; Cart; MenuFrame, MenuManageFrame |
| address.py, courier.py, payment.py, order.py, ui_order.py | P3 | Address(+Repo), Courier(+Repo), Payment classes, OrderRepository (place_order transaction), AddressFrame/CheckoutFrame/OrderStatusFrame |
| staff.py, ui_staff.py | P4 | StaffRepository, ReportRepository; staff screens + ReportFrame |
| image_utils.py | shared | photo loading helper used by ui_menu |

Rules: ui_* files never write SQL; entity files never import ui_* files.

Roles (report FR-17): manager = everything; cashier = orders (any status, cancel), no delete; worker = orders (set 'preparing' only) + menu availability.
Defined once in user.py (PERMISSIONS). Order statuses defined once in order.py (ORDER_STATUSES). Tax rate defined once in cart.py (TAX_RATE).
Existing database: run  ALTER TABLE "User" ADD CONSTRAINT check_role CHECK (role IS NULL OR role IN ('manager','cashier','worker'));
