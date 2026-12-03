-- Sample data for testing (run after creating the tables)
insert into Menu_Item (name, price, description, category, is_fav_food) values
 ('Nasi Goreng Spesial', 28000, 'Fried rice with chicken, egg and crackers', 'Main Course', true),
 ('Mie Goreng',           25000, 'Stir-fried noodles with vegetables',        'Main Course', false),
 ('Ayam Bakar',           32000, 'Grilled chicken with sambal',               'Main Course', true),
 ('Es Teh Manis',          6000, 'Sweet iced tea',                            'Drink',       false),
 ('Es Jeruk',              9000, 'Fresh orange juice with ice',               'Drink',       false),
 ('Pisang Goreng',        15000, 'Fried banana with cheese',                  'Dessert',     false);

insert into Package_Item (package_name, package_price, package_description) values
 ('Paket Hemat 1', 32000, 'Nasi Goreng Spesial + Es Teh Manis'),
 ('Paket Keluarga', 85000, 'Ayam Bakar, Mie Goreng, 2 drinks');

insert into Includes (package_item_id, item_id)
select p.package_item_id, m.item_id from Package_Item p, Menu_Item m
where (p.package_name = 'Paket Hemat 1'  and m.name in ('Nasi Goreng Spesial','Es Teh Manis'))
   or (p.package_name = 'Paket Keluarga' and m.name in ('Ayam Bakar','Mie Goreng','Es Teh Manis','Es Jeruk'));
