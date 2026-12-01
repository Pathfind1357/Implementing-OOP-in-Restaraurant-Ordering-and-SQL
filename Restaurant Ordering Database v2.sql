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
	constraint	check_user_type	check (user_type in ('customer', 'staff'))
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