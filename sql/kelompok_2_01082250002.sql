-- Audit Konsistensi Pembayaran Pesanan Bagi Kasir/Admin
-- 		Penjelasan:
-- 		Kasir/admin keuangan restoran perlu cek ulang dalam memastikan angka tiap pesanan konsisten dengan sesama.
--		Hal ini seperti harga item yang dipesan, subtotal, pajak, ongkos kirim, total pesanan, dan jumlah asli 
--		pembayaran pelanggan. Ketidaksesuaian dapat terjadi pada saat subtotal tidak diperbarui setelah item berubah, 
--		atau human error dalam kesalahan mencatat pembayaran. Dengan melakukan pemeriksaan, kasir dapat menentukan 
-- 		pesanan mana yang perlu dikoreksi dan pembayaran yang mana perlu di tidaklanjuti sebelum memberikan laporan pendapatan.
--
--		Tabel yang perlu digunakan:
--		Order_Details 	- Sumber harga sebenarnya
--		Orders			- Subtotal, pajak, dan total tersimpan
--		Delivery		- Ongkos kirim
--		Payment			- Jumlah yang dibayar
--		"User"			- Nama pelanggan pada hasil audit
--		
--		Fungsi:
--		fn_audit_order		- Menghitung ulang nilai yang seharusnya dan
-- 							memberikan status pada setiap pesanan
--		Prosedur:
--		pr_perbaiki_order 	- Memperbaiki total pesanan salah

------------ Data Dummy bagi Scenario ------------
insert into Orders (customer_id, staff_id, sub_total, tax, total, status, order_time) values
	(1, 4,	60000, 6600, 76600, 'completed',  '2026-11-23 12:00:00'), -- Sub total low
	(2, 5,	52000, 5720, 69720, 'completed',  '2026-11-23 18:40:00'), -- Order correct, Payment wrong
	(1, 5,	43000, 4730, 57730, 'completed',  '2026-11-24 13:00:00'); -- Completed, not paid

insert into Order_Details (order_id, item_id, package_item_id, unit_price, quantity, notes) values 
	(6, 3,	null, 40000, 1, null),
	(6, 6, 	null, 15000, 2, null),   ---> sub_total 70000
	(7, 2, 	null, 32000, 1, null),   
	(7, 7, 	null, 20000, 1, null),   ---> sub_total 52000
	(8, 1, 	null, 35000, 1, null),   
	(8, 5, 	null,  8000, 1, null); 

insert into payment (order_id, amount, payment_status, method, paid_at) values
	(6, 76600, 'paid', 'QRIS', '2026-11-23 12:11:00'),
	(7, 65000, 'paid', 'Cash', '2026-11-23 18:35:00'); 
	
insert into Delivery (order_id, courier_id, address_id, delivery_fee) values
	(6, 1, 1, 10000),
	(7, 2, 3, 12000),
	(8, 1, 2, 10000);

-- Check Orders & Payment
select o.order_id, o.total as stored_total, p.amount as paid
from Orders o left join payment p on p.order_id = o.order_id
where o.order_id >= 6 order by o.order_id;

/* fn_audit_order
   Tujuan    : memeriksa konsistensi angka keuangan setiap pesanan pada suatu
               periode: item -> sub_total -> pajak 11% -> ongkir -> total -> pembayaran
   Parameter : p_tgl_awal, p_tgl_akhir (rentang tanggal pesanan, inklusif)
   Kembalian : order_id, customer, status_order, total_tersimpan,
               total_seharusnya, jumlah_dibayar, status_audit
   Pembuat   : Bryan Christoff Patrick Wantah */

CREATE OR REPLACE FUNCTION fn_audit_order(p_tgl_awal date, p_tgl_akhir date)
RETURNS TABLE (order_id int, customer varchar, status_order varchar,
               total_tersimpan numeric, total_seharusnya numeric,
               jumlah_dibayar numeric, status_audit text)
as $$
begin
	-- Blok 1: validasi parameter
	IF p_tgl_awal IS NULL OR p_tgl_akhir IS NULL THEN
		RAISE EXCEPTION 'Tanggal awal dan tanggal akhir wajib diisi';
	END IF;
	IF p_tgl_awal > p_tgl_akhir THEN
		RAISE EXCEPTION 'Tanggal awal (%) tidak boleh setelah tanggal akhir (%)',
			p_tgl_awal, p_tgl_akhir;
	END IF;
	
	-- Blok 2: kumpulkan data dasar, lalu hitung ulang nilai yang seharusnya
	RETURN QUERY
	WITH dasar AS (
		SELECT o.order_id AS d_order_id,
		       c.name AS d_customer,
		       o.status AS d_status,
		       o.total AS d_total,
		       -- sub_total asli dari item; 0 jika pesanan tidak punya item
		       CASE WHEN dt.sub IS NULL THEN 0 ELSE dt.sub END AS d_sub,
		       -- ongkir; 0 jika pesanan tidak punya data pengiriman
		       CASE WHEN dl.delivery_fee IS NULL THEN 0 ELSE dl.delivery_fee END AS d_ongkir,
		       p.amount AS d_dibayar
		FROM Orders o
		JOIN "User" c ON c.user_id = o.customer_id
		LEFT JOIN (SELECT od.order_id, SUM(od.unit_price * od.quantity) AS sub
		           FROM Order_Details od
		           GROUP BY od.order_id) dt ON dt.order_id = o.order_id
		LEFT JOIN Delivery dl ON dl.order_id = o.order_id
		LEFT JOIN payment p   ON p.order_id = o.order_id
		WHERE o.order_time::date BETWEEN p_tgl_awal AND p_tgl_akhir
	),
	hitung as (
		SELECT d.*,
		       -- sub_total + pajak 11% (dibulatkan) + ongkir
		       d.d_sub + ROUND(d.d_sub * 0.11, 0) + d.d_ongkir AS h_seharusnya
		FROM dasar d
	)
	SELECT h.d_order_id, h.d_customer, h.d_status, h.d_total, h.h_seharusnya, h.d_dibayar,
	       CASE
	         WHEN h.d_dibayar IS NULL AND h.d_status = 'completed' THEN 'BELUM DIBAYAR'
	         WHEN h.d_dibayar IS NULL THEN 'MENUNGGU PEMBAYARAN'
	         WHEN h.d_total <> h.h_seharusnya THEN 'TOTAL SALAH'
	         WHEN h.d_dibayar <> h.h_seharusnya THEN 'PEMBAYARAN TIDAK SESUAI'
	         ELSE 'OK'
	       END
	FROM hitung h
	ORDER BY h.d_order_id;
	
	-- Blok 3: periode tanpa pesanan
	IF NOT FOUND THEN
		RAISE NOTICE 'Tidak ada pesanan pada periode % sampai %', p_tgl_awal, p_tgl_akhir;
	END IF;
end;
$$ language plpgsql;

SELECT * FROM fn_audit_order('2026-11-20', '2026-11-22');  -- all OK
SELECT * FROM fn_audit_order('2026-11-23', '2026-11-30');  -- 4, 5, 6, 7, 8
SELECT * FROM fn_audit_order('2025-01-01', '2025-01-31');  -- 0 rows + NOTICE
SELECT * FROM fn_audit_order('2026-11-30', '2026-11-01');  -- error message


/* pr_perbaiki_order
   Tujuan    : menghitung ulang sub_total, pajak 11%, dan total satu pesanan dari
               item-itemnya, lalu memperbaiki tabel Orders bila ada yang salah.
               Tabel Payment tidak diubah; selisih pembayaran hanya dilaporkan.
   Parameter : p_order_id (id pesanan yang diperbaiki)
   Kembalian : tidak ada (hasil dilaporkan lewat NOTICE)
   Pembuat   : Bryan Christoff Patrick Wantah */

CREATE OR REPLACE PROCEDURE pr_perbaiki_order(p_order_id int)
LANGUAGE plpgsql AS $$
DECLARE
	v_total_lama	numeric;
	v_sub			numeric;
	v_ongkir		numeric;
	v_pajak			numeric;
	v_total_baru	numeric;
	v_dibayar		numeric;
BEGIN
	-- Blok 1: pastikan pesanan ada
	SELECT o.total INTO v_total_lama
	FROM Orders o
	WHERE o.order_id = p_order_id;

	IF NOT FOUND THEN
		RAISE EXCEPTION 'Pesanan dengan id % tidak ditemukan', p_order_id;
	END IF;

	-- Blok 2: hitung ulang dari item dan ongkir
	SELECT SUM(od.unit_price * od.quantity) INTO v_sub
	FROM Order_Details od
	WHERE od.order_id = p_order_id;

	IF v_sub IS NULL THEN
		RAISE EXCEPTION 'Pesanan % tidak memiliki item, tidak bisa dihitung ulang', p_order_id;
	END IF;

	SELECT dl.delivery_fee INTO v_ongkir
	FROM Delivery dl
	WHERE dl.order_id = p_order_id;

	IF NOT FOUND THEN
		v_ongkir := 0;
	END IF;

	v_pajak := ROUND(v_sub * 0.11, 0);
	v_total_baru := v_sub + v_pajak + v_ongkir;

	-- Blok 3: perbaiki Orders hanya jika memang ada yang berbeda
	IF v_total_lama = v_total_baru THEN
		RAISE NOTICE 'Pesanan % sudah benar (total %), tidak ada yang diubah',
			p_order_id, v_total_baru;
	ELSE
		UPDATE Orders
		SET sub_total = v_sub,
		    tax = v_pajak,
		    total = v_total_baru
		WHERE order_id = p_order_id;

		RAISE NOTICE 'Pesanan % diperbaiki: total % menjadi %',
			p_order_id, v_total_lama, v_total_baru;
	END IF;

	-- Blok 4: bandingkan dengan pembayaran (hanya dilaporkan, tidak diubah)
	SELECT p.amount INTO v_dibayar
	FROM payment p
	WHERE p.order_id = p_order_id;

	IF NOT FOUND THEN
		RAISE NOTICE 'Pesanan % belum memiliki pembayaran', p_order_id;
	ELSIF v_dibayar <> v_total_baru THEN
		RAISE NOTICE 'Perhatian: pembayaran % berbeda % dari total yang benar (%), perlu ditindaklanjuti',
			v_dibayar, v_total_baru - v_dibayar, v_total_baru;
	END IF;
END;
$$;

-- Test
-- 1. Order 6: before, fix, after
SELECT order_id, sub_total, tax, total FROM Orders WHERE order_id = 6;
CALL pr_perbaiki_order(6);
SELECT order_id, sub_total, tax, total FROM Orders WHERE order_id = 6;

-- 2. Order already correct
CALL pr_perbaiki_order(1);

-- 3. Order does not exist
CALL pr_perbaiki_order(999);

-- 4. Order correct but payment short (order 7)
CALL pr_perbaiki_order(7);

SELECT order_id, sub_total, tax, total FROM Orders WHERE order_id = 7;
CALL pr_perbaiki_order(7);
SELECT order_id, sub_total, tax, total FROM Orders WHERE order_id = 7;



/*
-- Clean Up
delete from Delivery      where order_id >= 6;
delete from payment       where order_id >= 6;
delete from Order_Details where order_id >= 6;
delete from Orders        where order_id >= 6;

alter table Orders        alter column order_id         restart with 6;
alter table Order_Details alter column order_details_id restart with 12;
alter table payment       alter column payment_id       restart with 5;
alter table Delivery      alter column delivery_id      restart with 6;
*/
