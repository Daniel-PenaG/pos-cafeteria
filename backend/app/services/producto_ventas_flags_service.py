"""Flags de catálogo para ventas sin cargar /contexto por producto."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import CategoriaExtraModel, ProductoExtraModel, ProductoModel
from app.services.promocion_service import listar_aplicables, listar_combos_producto


def ids_sin_toque_directo_ventas(db: Session, productos: list[ProductoModel]) -> set[int]:
    if not productos:
        return set()
    ids = {int(p.id_producto) for p in productos}
    bloqueados: set[int] = set()

    directos = (
        db.query(ProductoExtraModel.id_producto)
        .filter(ProductoExtraModel.id_producto.in_(ids))
        .distinct()
        .all()
    )
    bloqueados.update(int(r[0]) for r in directos)

    cat_por_producto = {int(p.id_producto): int(p.id_categoria) for p in productos}
    cat_ids = set(cat_por_producto.values())
    cats_con_extra = {
        int(r[0])
        for r in db.query(CategoriaExtraModel.id_categoria)
        .filter(CategoriaExtraModel.id_categoria.in_(cat_ids))
        .distinct()
        .all()
    }
    if cats_con_extra:
        for pid, cid in cat_por_producto.items():
            if cid in cats_con_extra:
                bloqueados.add(pid)

    for producto in productos:
        pid = int(producto.id_producto)
        if listar_combos_producto(db, pid, producto=producto):
            bloqueados.add(pid)
            continue
        if listar_aplicables(db, producto):
            bloqueados.add(pid)

    return bloqueados


def marcar_toque_directo_ventas(db: Session, productos: list[ProductoModel]) -> dict[int, bool]:
    bloqueados = ids_sin_toque_directo_ventas(db, productos)
    return {int(p.id_producto): int(p.id_producto) not in bloqueados for p in productos}