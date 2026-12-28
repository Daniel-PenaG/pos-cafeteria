-- Revertir solo columnas nuevas (no restaura desglose histórico)
ALTER TABLE insumos DROP COLUMN IF EXISTS stock_bodega;
ALTER TABLE insumos DROP COLUMN IF EXISTS stock_cafeteria;