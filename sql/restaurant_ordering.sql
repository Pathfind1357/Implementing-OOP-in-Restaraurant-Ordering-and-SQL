drop table if exists Delivery, Payment, Order_Details, Orders, Includes, Package_Item, Menu_Item, Courier, Address, "User" cascade;

-- 1. User (Customer + staff)
create table "User" (
	user_id				int generated always as identity primary key,
	name				varchar(50) 		not null,
	password_hash		varchar(300)		not null,
	user_type			varchar(20)			not null,
	phone				varchar(20)			null,			-- Customer
	email				varchar(100)		null unique, 	-- Customer
	username			varchar(50)			null unique, 	-- Staff
	role				varchar(30)			null,			-- staff 
	constraint	check_user_type	check (user_type in ('customer', 'staff')),
	constraint	check_role		check (role is null or role in ('manager', 'cashier', 'worker'))
);

-- 2. Address
create table address (
	address_id			int	generated always as identity primary key,
	user_id				int					not null,
	full_address		varchar(300)		not null,
	label				varchar(30),
	city				varchar(50),
	constraint	fk_address_user 	foreign key (user_id) 			references "User"(user_id)
);

-- 3. Courier
create table Courier (
	id_courier			int generated always as identity primary key,
	contact				varchar(20)			not null,
	delivery_options	varchar(50)
);

-- 4. Menu_Item
create table Menu_Item (
	item_id				int generated always as identity primary key,
	name				varchar(100)		not null,
	price				decimal(15,0)		not null, 
	description			text,
	image				varchar(255),
	category			varchar(50),
	is_available		boolean 			not null default true,
	is_fav_food			boolean				not null default false
);

-- 5.Package_Item
create table Package_Item (
	package_item_id		int generated always as identity primary key,
	package_price		decimal(15,0) 		not null,
	package_name		varchar(100)		not null,
	package_description	text,
	package_available	boolean				not null default true
);


-- 6. Includes (Junction table: Package_Item <-> Menu_Item)
create table Includes (
	package_item_id 	int 				null,
	item_id				int					null,
	primary key (package_item_id, item_id),
	constraint 	fk_includes_package	foreign key (package_item_id) 	references Package_Item(package_item_id),
	constraint	fk_includes_item	foreign key (item_id)			references Menu_Item(item_id)
);

-- 7. Orders (customer_id = who placed it, staff_id = who handled it)
create table Orders (
	order_id			int generated always as identity primary key,
	customer_id			int					not null,
	staff_id			int					null,
	sub_total			decimal(15,0)		not null default 0,
	total				decimal(15,0)		not null default 0,
	tax					decimal(15,0)		not null default 0,
	status				varchar(20)			not null default 'pending',
	order_time			timestamp 			not null default current_timestamp,	
	constraint	fk_orders_customer 	foreign key (customer_id) 		references "User"(user_id),
	constraint	fk_orders_staff 	foreign key (staff_id) 			references "User"(user_id)
);

-- 8. Order_Details
create table Order_Details (
	order_details_id	int generated always as identity primary key,
	order_id			int					not null,
	item_id				int					null,
	package_item_id		int 				null,
	unit_price			decimal(15,0)		not null,
	quantity			int					not null,
	notes				varchar(300),
	constraint	fk_details_order	foreign key (order_id)			references Orders(order_id),
	constraint 	fk_details_item		foreign key (item_id)			references Menu_Item(item_id),
	constraint 	fk_details_package 	foreign key (package_item_id)	references Package_Item(package_item_id),
	constraint	chk_details_one_of	check ((item_id is null) <> (package_item_id is null))
);

-- 9. Payment (UNIQUE order_id = at most one per order)
create table payment (
	payment_id			int generated always as identity primary key,
	order_id			int					not null unique,
	amount				decimal(15,0)		not null,
	payment_status		varchar(20)			not null default 'pending',
	method				varchar(30),
	paid_at				timestamp 			null,
	constraint	fk_payment_order 	foreign key (order_id)			references Orders(order_id)
);
	
-- 10. Delivery (UNIQUE order_id = at most one per order)
create table Delivery (
	delivery_id			int	generated always as identity primary key,
	order_id			int					not null unique,
	courier_id			int					not null,
	address_id			int					not null,
	delivery_fee 		decimal(15,0)		not null default 0,
	constraint	fk_delivery_order		foreign key (order_id)			references Orders(order_id),
	constraint 	fk_delivery_courirer 	foreign key (courier_id)		references Courier(id_courier),
	constraint 	fk_delivery_address		foreign key (address_id)		references Address(address_id)
);

-- Dummy data for the restaurant ordering schema (PostgreSQL)
-- Run ONCE, right after the schema script, on empty tables.
-- IDs are generated automatically (GENERATED ALWAYS), so they are not written here.
-- Rows are inserted in a fixed order, so the IDs come out as 1, 2, 3, ... and the
-- foreign keys below rely on that. To run this again, re-run the schema script first.
-- Prices are in rupiah. Order totals: total = sub_total + tax (11%) + delivery_fee.

-- 1. User: ids 1-3 customers, 4-6 staff (password hashes are fake, for testing only)
insert into "User" (name, password_hash, user_type, phone, email, username, role) values
	('Budi Santoso',  'fakehash_budi',  'customer', '081234567801', 'budi@mail.com',  null,           null),
	('Siti Rahma',    'fakehash_siti',  'customer', '081234567802', 'siti@mail.com',  null,           null),
	('Andi Wijaya',   'fakehash_andi',  'customer', '081234567803', 'andi@mail.com',  null,           null),
	('Rina Kusuma',   'fakehash_rina',  'staff',    null,          null,              'rina.kasir',   'cashier'),
	('Doni Pratama',  'fakehash_doni',  'staff',    null,          null,              'doni.manager', 'manager'),
	('Wawan Setiawan','fakehash_wawan', 'staff',    null,          null,              'wawan.worker', 'worker');

-- 2. Address: ids 1-2 Budi, 3 Siti, 4 Andi
insert into address (user_id, full_address, label, city) values
	(1, 'Jl. Merdeka No. 10',        'Home',   'Jakarta'),
	(1, 'Jl. Sudirman Kav. 25',      'Office', 'Jakarta'),
	(2, 'Jl. Dago Atas No. 5',       'Home',   'Bandung'),
	(3, 'Jl. Darmo Permai No. 18',   'Home',   'Surabaya');

-- 3. Courier: ids 1-3
insert into Courier (contact, delivery_options) values
	('081200000001', 'motorbike'),
	('081200000002', 'motorbike'),
	('081200000003', 'bicycle');

-- 4. Menu_Item: ids 1-8 (item 8 is unavailable, to test availability)
insert into Menu_Item (name, price, description, image, category, is_available, is_fav_food) values
	('Nasi Goreng Spesial',    35000, 'Fried rice with egg and chicken',  'nasi_goreng.jpg',  'Main',    true,  true),
	('Mie Goreng',             32000, 'Fried noodles with vegetables',    'mie_goreng.jpg',   'Main',    true,  false),
	('Ayam Bakar',             40000, 'Grilled chicken with sambal',      'ayam_bakar.jpg',   'Main',    true,  true),
	('Spaghetti Bolognese',    45000, 'Pasta with beef tomato sauce',     'spaghetti.jpg',    'Main',    true,  false),
	('Es Teh Manis',            8000, 'Sweet iced tea',                   'es_teh.jpg',       'Drink',   true,  false),
	('Jus Jeruk',              15000, 'Fresh orange juice',               'jus_jeruk.jpg',    'Drink',   true,  false),
	('Kentang Goreng',         20000, 'French fries',                     'kentang.jpg',      'Snack',   true,  false),
	('Pudding Coklat',         18000, 'Chocolate pudding',                'pudding.jpg',      'Dessert', false, false);

-- 5. Package_Item: ids 1-3
insert into Package_Item (package_price, package_name, package_description, package_available) values
	(40000,  'Paket Hemat',     'Nasi goreng + es teh',                           true),
	(95000,  'Paket Keluarga',  'Ayam bakar, mie goreng, kentang goreng, jus',    true),
	(28000,  'Paket Manis',     'Pudding coklat + jus jeruk',                     true);

-- 6. Includes: which menu items are in which package
insert into Includes (package_item_id, item_id) values
	(1, 1), (1, 5),
	(2, 3), (2, 2), (2, 7), (2, 6),
	(3, 8), (3, 6);

-- 7. Orders: ids 1-5
-- order 4 is pending with no staff and no payment yet; order 5 is on its way
insert into Orders (customer_id, staff_id, sub_total, tax, total, status, order_time) values
	(1, 4,    86000,  9460, 105460, 'completed',  '2026-11-20 12:15:00'),
	(2, 5,    95000, 10450, 117450, 'completed',  '2026-11-21 18:40:00'),
	(1, 4,   119000, 13090, 147090, 'completed',  '2026-11-22 19:05:00'),
	(3, null, 73000,  8030,  91030, 'pending',    '2026-11-25 11:30:00'),
	(2, 5,    64000,  7040,  83040, 'delivering', '2026-11-26 13:00:00');

-- 8. Order_Details: each line is either a menu item or a package
insert into Order_Details (order_id, item_id, package_item_id, unit_price, quantity, notes) values
	(1, 1,    null, 35000, 2, 'extra spicy'),
	(1, 5,    null,  8000, 2, null),
	(2, null, 1,    40000, 1, null),
	(2, 3,    null, 40000, 1, 'no sambal'),
	(2, 6,    null, 15000, 1, null),
	(3, null, 2,    95000, 1, null),
	(3, 5,    null,  8000, 3, 'less ice'),
	(4, 4,    null, 45000, 1, null),
	(4, 7,    null, 20000, 1, null),
	(4, 5,    null,  8000, 1, null),
	(5, 2,    null, 32000, 2, null);

-- 9. Payment: order 4 has no payment yet
insert into payment (order_id, amount, payment_status, method, paid_at) values
	(1, 105460, 'paid', 'QRIS',       '2026-11-20 12:16:00'),
	(2, 117450, 'paid', 'Debit Card', '2026-11-21 18:41:00'),
	(3, 147090, 'paid', 'Cash',       '2026-11-22 19:40:00'),
	(5,  83040, 'paid', 'QRIS',       '2026-11-26 13:01:00');

-- 10. Delivery: one per order, and the address belongs to the customer who ordered
insert into Delivery (order_id, courier_id, address_id, delivery_fee) values
	(1, 1, 1, 10000),
	(2, 2, 3, 12000),
	(3, 1, 2, 15000),
	(4, 3, 4, 10000),
	(5, 2, 3, 12000);


-- ===== Test queries (run them one at a time with Ctrl+Enter) =====

-- A. Best sellers (aggregation report, menu items and packages together)
select coalesce(m.name, p.package_name) as item,
       sum(od.quantity) as sold,
       sum(od.quantity * od.unit_price) as revenue
from Order_Details od
left join Menu_Item m    on m.item_id = od.item_id
left join Package_Item p on p.package_item_id = od.package_item_id
group by coalesce(m.name, p.package_name)
order by sold desc;

-- B. Revenue per month
select date_trunc('month', order_time) as month,
       count(*) as orders,
       sum(total) as revenue
from Orders
group by 1
order by 1;

-- C. Packages customers can order now (Paket Manis should be missing: pudding is unavailable)
select p.package_item_id, p.package_name, p.package_price
from Package_Item p
where p.package_available
  and exists (select 1 from Includes i where i.package_item_id = p.package_item_id)
  and not exists (
      select 1
      from Includes i
      join Menu_Item m on m.item_id = i.item_id
      where i.package_item_id = p.package_item_id
        and not m.is_available
  );

-- D. Orders with their customer, staff, courier and delivery address
select o.order_id, c.name as customer, s.name as staff, o.status,
       cr.contact as courier, a.label, a.city, o.total
from Orders o
join "User" c      on c.user_id = o.customer_id
left join "User" s on s.user_id = o.staff_id
join Delivery d    on d.order_id = o.order_id
join Courier cr    on cr.id_courier = d.courier_id
join Address a     on a.address_id = d.address_id
order by o.order_id;

-- E. Data check: should return 0 rows (a delivery address must belong to the customer)
select d.delivery_id
from Delivery d
join Orders o  on o.order_id = d.order_id
join Address a on a.address_id = d.address_id
where a.user_id <> o.customer_id;