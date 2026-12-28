-- Inventario dual: bodega + cafetería (sucursal)
ALTER TABLE insumos ADD COLUMN IF NOT EXISTS stock_bodega NUMERIC(12, 3) DEFAULT 0;
ALTER TABLE insumos ADD COLUMN IF NOT EXISTS stock_cafeteria NUMERIC(12, 3) DEFAULT 0;

UPDATE insumos
SET
  stock_cafeteria = COALESCE(stock_actual, 0),
  stock_bodega = 0
WHERE COALESCE(stock_bodega, 0) = 0
  AND COALESCE(stock_cafeteria, 0) = 0
  AND COALESCE(stock_actual, 0) <> 0;

UPDATE insumos
SET stock_actual = COALESCE(stock_bodega, 0) + COALESCE(stock_cafeteria, 0);