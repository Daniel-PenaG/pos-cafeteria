"""Inventario bodega + cafetería."""
from __future__ import annotations

from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models.models import CategoriaModel, InsumoModel, ProductoModel, RecetaInsumoModel, RecetaModel
from app.services.inventario_service import sync_stock_total, traspaso_bodega_a_cafeteria


def _session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    return Session(), engine


def test_compra_sube_bodega_y_traspaso_a_cafeteria():
    from app.models.models import CompraModel, DetalleCompraModel

    db, engine = _session()
    try:
        ins = InsumoModel(
            nombre="Leche",
            unidad="L",
            stock_bodega=0,
            stock_cafeteria=10,
            stock_minimo=5,
            costo_unitario=Decimal("1"),
        )
        sync_stock_total(ins)
        db.add(ins)
        db.commit()

        ins.stock_bodega = float(ins.stock_bodega or 0) + 50
        sync_stock_total(ins)
        db.commit()
        db.refresh(ins)
        assert float(ins.stock_bodega) == 50
        assert float(ins.stock_cafeteria) == 10
        assert float(ins.stock_actual) == 60

        traspaso_bodega_a_cafeteria(db, ins, 20)
        db.commit()
        db.refresh(ins)
        assert float(ins.stock_bodega) == 30
        assert float(ins.stock_cafeteria) == 30
        assert float(ins.stock_actual) == 60
    finally:
        db.close()
        engine.dispose()


def test_venta_descuenta_solo_cafeteria():
    from app.services.venta_inventario import descontar_stock_venta
    from app.schemas.ventas import DetalleVentaItem

    db, engine = _session()
    try:
        cat = CategoriaModel(nombre="Bebidas")
        db.add(cat)
        db.flush()
        prod = ProductoModel(
            nombre="Latte",
            id_categoria=cat.id_categoria,
            precio_venta=Decimal("48"),
            activo=True,
        )
        db.add(prod)
        ins = InsumoModel(
            nombre="Leche",
            unidad="ml",
            stock_bodega=1000,
            stock_cafeteria=100,
            stock_minimo=10,
            costo_unitario=Decimal("0.01"),
        )
        sync_stock_total(ins)
        db.add(ins)
        db.flush()
        rec = RecetaModel(id_producto=prod.id_producto, nombre="R", activo=True, costo_total=1)
        db.add(rec)
        db.flush()
        db.add(RecetaInsumoModel(id_receta=rec.id_receta, id_insumo=ins.id_insumo, cantidad=Decimal("40")))
        db.commit()

        detalles = [
            DetalleVentaItem(
                id_producto=prod.id_producto,
                cantidad=1,
                precio_unitario=48,
                extras=[],
            )
        ]
        descontar_stock_venta(db, 1, detalles)
        db.commit()
        db.refresh(ins)
        assert float(ins.stock_cafeteria) == 60
        assert float(ins.stock_bodega) == 1000
        assert float(ins.stock_actual) == 1060
    finally:
        db.close()
        engine.dispose()