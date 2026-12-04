CREATE OR REPLACE VIEW v_penjualan_menu_lunas AS
SELECT
    o.order_id,
    o.order_time::DATE AS tgl_order,
    u.user_id AS customer_id,
    p.method AS metode_bayar,
    m.item_id,
    m.name AS nama_menu,
    m.category AS kategori,
    od.quantity,
    (od.quantity * od.unit_price) AS omzet_baris
FROM Orders o
JOIN "User" u ON u.user_id = o.customer_id
JOIN payment p ON p.order_id = o.order_id
JOIN Order_Details od ON od.order_id = o.order_id
JOIN Menu_Item m ON m.item_id = od.item_id
WHERE o.status = 'completed'
  AND p.payment_status = 'paid'
  AND u.user_type = 'customer';

CREATE OR REPLACE FUNCTION fn_evaluasi_menu_unggulan(
    p_tgl_awal DATE,
    p_tgl_akhir DATE,
    p_min_pelanggan INT DEFAULT 2
)
RETURNS TABLE (
    item_id INT,
    kategori VARCHAR,
    nama_menu VARCHAR,
    total_terjual BIGINT,
    pelanggan_unik BIGINT,
    total_omzet NUMERIC,
    rata2_kategori NUMERIC
)
LANGUAGE plpgsql AS $$
BEGIN
    IF p_tgl_awal > p_tgl_akhir THEN
        RAISE EXCEPTION 'Tanggal awal (%) tidak boleh melebihi tanggal akhir (%)', p_tgl_awal, p_tgl_akhir;
    END IF;

    IF p_min_pelanggan < 1 THEN
        RAISE EXCEPTION 'Minimal pelanggan unik (%) harus >= 1', p_min_pelanggan;
    END IF;

    RETURN QUERY
    WITH rekap_menu AS (
        SELECT
            v.item_id,
            v.kategori,
            v.nama_menu,
            SUM(v.quantity) AS total_terjual,
            COUNT(DISTINCT v.customer_id) AS pelanggan_unik,
            SUM(v.omzet_baris) AS total_omzet
        FROM v_penjualan_menu_lunas v
        WHERE v.tgl_order BETWEEN p_tgl_awal AND p_tgl_akhir
        GROUP BY v.item_id, v.kategori, v.nama_menu
    )
    SELECT
        r.item_id,
        r.kategori,
        r.nama_menu,
        r.total_terjual,
        r.pelanggan_unik,
        r.total_omzet,
        ROUND((
            SELECT AVG(r2.total_omzet)
            FROM rekap_menu r2
            WHERE r2.kategori = r.kategori
        ), 0) AS rata2_kategori
    FROM rekap_menu r
    WHERE r.pelanggan_unik >= p_min_pelanggan
      AND r.total_omzet > (
          SELECT AVG(r2.total_omzet)
          FROM rekap_menu r2
          WHERE r2.kategori = r.kategori
      )
    ORDER BY r.kategori ASC, r.total_omzet DESC;
END;
$$;

CREATE OR REPLACE FUNCTION fn_ringkasan_omzet_rollup(
    p_tgl_awal  DATE,
    p_tgl_akhir DATE
)
RETURNS TABLE (
    kategori VARCHAR,
    metode_bayar VARCHAR,
    jumlah_transaksi BIGINT,
    total_omzet NUMERIC
)
LANGUAGE plpgsql AS $$
BEGIN
    IF p_tgl_awal > p_tgl_akhir THEN
        RAISE EXCEPTION 'Rentang tanggal tidak valid: % s/d %', p_tgl_awal, p_tgl_akhir;
    END IF;

    RETURN QUERY
    SELECT
        COALESCE(v.kategori, 'GRAND TOTAL')::VARCHAR,
        COALESCE(v.metode_bayar, 'SUBTOTAL KATEGORI')::VARCHAR,
        COUNT(DISTINCT v.order_id),
        SUM(v.omzet_baris)
    FROM v_penjualan_menu_lunas v
    WHERE v.tgl_order BETWEEN p_tgl_awal AND p_tgl_akhir
    GROUP BY ROLLUP (v.kategori, v.metode_bayar)
    ORDER BY v.kategori NULLS LAST, v.metode_bayar NULLS LAST;
END;
$$;

CREATE OR REPLACE PROCEDURE pr_perbarui_menu_favorit(
    p_tgl_awal DATE,
    p_tgl_akhir DATE,
    p_min_pelanggan INT DEFAULT 2
)
LANGUAGE plpgsql AS $$
DECLARE
    v_baris  RECORD;
    v_jumlah INT := 0;
BEGIN
    -- Reset status favorit sebelum pembaruan periode baru
    UPDATE Menu_Item SET is_fav_food = FALSE WHERE is_fav_food = TRUE;

    FOR v_baris IN
        SELECT * FROM fn_evaluasi_menu_unggulan(p_tgl_awal, p_tgl_akhir, p_min_pelanggan)
    LOOP
        UPDATE Menu_Item
        SET is_fav_food = TRUE
        WHERE item_id = v_baris.item_id;

        v_jumlah := v_jumlah + 1;
    END LOOP;

    IF v_jumlah = 0 THEN
        RAISE NOTICE 'Tidak ada menu yang memenuhi kriteria favorit pada periode % s/d %.', p_tgl_awal, p_tgl_akhir;
    ELSE
        RAISE NOTICE 'Berhasil memperbarui % menu menjadi menu favorit (is_fav_food = TRUE).', v_jumlah;
    END IF;
END;
$$;

CREATE OR REPLACE FUNCTION fn_validasi_menu_item()
RETURNS TRIGGER
LANGUAGE plpgsql AS $$
BEGIN
    NEW.name := TRIM(NEW.name);
    IF NEW.category IS NOT NULL THEN
        NEW.category := TRIM(NEW.category);
    END IF;

    IF NEW.is_available = TRUE AND NEW.price = 0 THEN
        RAISE EXCEPTION 'Menu tersedia (%) tidak boleh memiliki harga 0.', NEW.name;
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_validasi_menu_item ON Menu_Item;
CREATE TRIGGER trg_validasi_menu_item
BEFORE INSERT OR UPDATE ON Menu_Item
FOR EACH ROW EXECUTE FUNCTION fn_validasi_menu_item();