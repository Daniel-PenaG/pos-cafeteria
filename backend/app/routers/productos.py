from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import CategoriaModel, ProductoModel , InsumoModel
from app.schemas.productos import (
    CategoriaCreate, CategoriaUpdate, Categoria,
    ProductoCreate, ProductoUpdate, Producto,
    InsumoCreate,
    InsumoUpdate,
    Insumo,
    InsumoActualizado,
    InsumoTraspasoRequest,
    ParaLlevarConfigUpdate,
)
from app.services import RecetaService
from app.exceptions import (
    RecursoNoEncontradoException,
    RecursoYaExisteException,
    DatosInvalidosException,
)
from app.utils.deps import require_admin
from app.utils.permisos import require_module

_cat_read = Depends(require_module(
    "/ventas",
    "/ventas-para-llevar",
    "/categorias",
    "/productos",
    "/promociones",
    "/extras-venta",
    "/para-llevar",
))
_cat_admin = [Depends(require_admin), Depends(require_module("/categorias"))]
_prod_read = Depends(require_module("/ventas", "/ventas-para-llevar", "/productos"))
_prod_admin = [Depends(require_admin), Depends(require_module("/productos"))]
_insumos_admin = [Depends(require_admin), Depends(require_module("/insumos"))]
_para_llevar_read = Depends(require_module("/ventas-para-llevar", "/para-llevar"))
_para_llevar_admin = [Depends(require_admin), Depends(require_module("/para-llevar"))]

router = APIRouter(
    prefix="/catalogo",
    tags=["Catálogo"],
)

# ============================
# CATEGORÍAS
# ============================
@router.post("/categorias", response_model=Categoria, dependencies=_cat_admin)
def crear_categoria(data: CategoriaCreate, db: Session = Depends(get_db)):
    if not data.nombre or data.nombre.strip() == "":
        raise DatosInvalidosException("El nombre de la categoría es requerido")
    
    nueva = CategoriaModel(nombre=data.nombre.strip())
    db.add(nueva)
    db.commit()
    db.refresh(nueva)
    return nueva

@router.get("/categorias", response_model=list[Categoria], dependencies=[_cat_read])
def listar_categorias(db: Session = Depends(get_db)):
    return db.query(CategoriaModel).all()

@router.get("/categorias/{id_categoria}", response_model=Categoria, dependencies=[_cat_read])
def obtener_categoria(id_categoria: int, db: Session = Depends(get_db)):
    categoria = db.query(CategoriaModel).filter(CategoriaModel.id_categoria == id_categoria).first()
    if not categoria:
        raise RecursoNoEncontradoException("Categoría no encontrada")
    return categoria

@router.put("/categorias/{id_categoria}", response_model=Categoria, dependencies=_cat_admin)
def actualizar_categoria(id_categoria: int, data: CategoriaUpdate, db: Session = Depends(get_db)):
    if not data.nombre or data.nombre.strip() == "":
        raise DatosInvalidosException("El nombre de la categoría es requerido")
    
    categoria = db.query(CategoriaModel).filter(CategoriaModel.id_categoria == id_categoria).first()
    if not categoria:
        raise RecursoNoEncontradoException("Categoría no encontrada")
    
    categoria.nombre = data.nombre.strip()
    db.commit()
    db.refresh(categoria)
    return categoria

@router.delete("/categorias/{id_categoria}", dependencies=_cat_admin)
def eliminar_categoria(id_categoria: int, db: Session = Depends(get_db)):
    categoria = db.query(CategoriaModel).filter(CategoriaModel.id_categoria == id_categoria).first()
    if not categoria:
        raise RecursoNoEncontradoException("Categoría no encontrada")
    
    db.delete(categoria)
    db.commit()
    return {"message": "Categoría eliminada correctamente"}


# ============================
# PRODUCTOS
# ============================
@router.post("/productos", response_model=Producto, dependencies=_prod_admin)
def crear_producto(data: ProductoCreate, db: Session = Depends(get_db)):
    if not data.nombre or data.nombre.strip() == "":
        raise DatosInvalidosException("El nombre del producto es requerido")
    
    if data.precio_venta <= 0:
        raise DatosInvalidosException("El precio de venta debe ser positivo")
    
    categoria = db.query(CategoriaModel).filter(CategoriaModel.id_categoria == data.id_categoria).first()
    if not categoria:
        raise RecursoNoEncontradoException("Categoría no encontrada")
    
    nuevo_producto = ProductoModel(
        nombre=data.nombre.strip(),
        id_categoria=data.id_categoria,
        precio_venta=data.precio_venta,
        activo=data.activo,
        para_llevar=bool(data.para_llevar),
    )
    db.add(nuevo_producto)
    db.commit()
    db.refresh(nuevo_producto)
    return nuevo_producto

@router.get("/productos", response_model=list[Producto], dependencies=[_prod_read])
def listar_productos(db: Session = Depends(get_db)):
    from app.services.producto_ventas_flags_service import marcar_toque_directo_ventas

    filas = db.query(ProductoModel).all()
    flags = marcar_toque_directo_ventas(db, filas)
    out: list[Producto] = []
    for p in filas:
        base = Producto.model_validate(p)
        out.append(base.model_copy(update={"toque_directo_ventas": flags[int(p.id_producto)]}))
    return out


@router.get("/productos/para-llevar", response_model=list[Producto], dependencies=[_para_llevar_read])
def listar_productos_para_llevar(db: Session = Depends(get_db)):
    return (
        db.query(ProductoModel)
        .filter(ProductoModel.para_llevar == True, ProductoModel.activo == True)
        .order_by(ProductoModel.nombre)
        .all()
    )


@router.put("/productos/para-llevar/config", dependencies=_para_llevar_admin)
def guardar_config_para_llevar(data: ParaLlevarConfigUpdate, db: Session = Depends(get_db)):
    ids = set(data.ids_productos or [])
    productos = db.query(ProductoModel).all()
    for producto in productos:
        producto.para_llevar = producto.id_producto in ids
    db.commit()
    return {"ok": True, "total": len(ids)}


@router.get(
    "/productos/restaurar-precios-historial",
    dependencies=_prod_admin,
)
def previsualizar_restaurar_precios_historial(db: Session = Depends(get_db)):
    """Lista precios de catálogo sugeridos desde ventas/pedidos (sin escribir)."""
    from app.services.precio_historial_service import previsualizar_restauracion_precios

    cambios = previsualizar_restauracion_precios(db)
    return {"actualizados": len(cambios), "cambios": cambios}


@router.post(
    "/productos/restaurar-precios-historial",
    dependencies=_prod_admin,
)
def restaurar_precios_historial(db: Session = Depends(get_db)):
    """
    Restaura precio_venta con el precio histórico más plausible por producto.
    Útil tras un recálculo automático que sobrescribió el menú (p. ej. cafés).
    """
    from app.services.precio_historial_service import restaurar_precios_desde_historial

    return restaurar_precios_desde_historial(db)


@router.get(
    "/productos/restaurar-precios-menu",
    dependencies=_prod_admin,
)
def previsualizar_restaurar_precios_menu(db: Session = Depends(get_db)):
    """Lista cambios según menú impreso (JSON en servidor), sin escribir."""
    from app.services.precio_menu_service import previsualizar_restauracion_precios_menu

    return previsualizar_restauracion_precios_menu(db)


@router.post(
    "/productos/restaurar-precios-menu",
    dependencies=_prod_admin,
)
def restaurar_precios_menu(db: Session = Depends(get_db)):
    """Aplica precio_venta del menú impreso por nombre de producto."""
    from app.services.precio_menu_service import restaurar_precios_desde_menu

    return restaurar_precios_desde_menu(db)


@router.get("/productos/{id_producto}", response_model=Producto, dependencies=[_prod_read])
def obtener_producto(id_producto: int, db: Session = Depends(get_db)):
    producto = db.query(ProductoModel).filter(ProductoModel.id_producto == id_producto).first()
    if not producto:
        raise RecursoNoEncontradoException("Producto no encontrado")
    return producto

@router.put("/productos/{id_producto}", response_model=Producto, dependencies=_prod_admin)
def actualizar_producto(id_producto: int, data: ProductoUpdate, db: Session = Depends(get_db)):
    if not data.nombre or data.nombre.strip() == "":
        raise DatosInvalidosException("El nombre del producto es requerido")
    
    if data.precio_venta <= 0:
        raise DatosInvalidosException("El precio de venta debe ser positivo")
    
    producto = db.query(ProductoModel).filter(ProductoModel.id_producto == id_producto).first()
    if not producto:
        raise RecursoNoEncontradoException("Producto no encontrado")
    
    categoria = db.query(CategoriaModel).filter(CategoriaModel.id_categoria == data.id_categoria).first()
    if not categoria:
        raise RecursoNoEncontradoException("Categoría no encontrada")
    
    producto.nombre = data.nombre.strip()
    producto.id_categoria = data.id_categoria
    producto.precio_venta = data.precio_venta
    producto.activo = data.activo
    producto.para_llevar = bool(data.para_llevar)
    db.commit()
    db.refresh(producto)
    return producto

@router.delete("/productos/{id_producto}", dependencies=_prod_admin)
def eliminar_producto(id_producto: int, db: Session = Depends(get_db)):
    producto = db.query(ProductoModel).filter(ProductoModel.id_producto == id_producto).first()
    if not producto:
        raise RecursoNoEncontradoException("Producto no encontrado")
    
    db.delete(producto)
    db.commit()
    return {"message": "Producto eliminado correctamente"}


# ============================
# INSUMOS
# ============================
def _insumo_a_schema(insumo: InsumoModel) -> Insumo:
    return Insumo(
        id_insumo=insumo.id_insumo,
        nombre=insumo.nombre,
        unidad=insumo.unidad,
        stock_bodega=float(insumo.stock_bodega or 0),
        stock_cafeteria=float(insumo.stock_cafeteria or 0),
        stock_actual=float(insumo.stock_actual or 0),
        stock_minimo=float(insumo.stock_minimo or 0),
        costo_unitario=float(insumo.costo_unitario) if insumo.costo_unitario is not None else None,
    )


def _stocks_desde_payload(data: InsumoCreate | InsumoUpdate) -> tuple[float, float]:
    bodega = float(getattr(data, "stock_bodega", 0) or 0)
    cafeteria = float(getattr(data, "stock_cafeteria", 0) or 0)
    if bodega == 0 and cafeteria == 0 and float(data.stock_actual or 0) > 0:
        cafeteria = float(data.stock_actual)
    return bodega, cafeteria


@router.post("/insumos", response_model=Insumo, dependencies=_insumos_admin)
def crear_insumo(data: InsumoCreate, db: Session = Depends(get_db)):
    from app.services.inventario_service import sync_stock_total

    if not data.nombre or data.nombre.strip() == "":
        raise DatosInvalidosException("El nombre del insumo es requerido")
    
    if not data.unidad or data.unidad.strip() == "":
        raise DatosInvalidosException("La unidad del insumo es requerida")

    bodega, cafeteria = _stocks_desde_payload(data)
    if data.stock_minimo < 0 or bodega < 0 or cafeteria < 0:
        raise DatosInvalidosException("Stock no puede ser negativo")
    
    nuevo_insumo = InsumoModel(
        nombre=data.nombre.strip(),
        unidad=data.unidad.strip(),
        stock_bodega=bodega,
        stock_cafeteria=cafeteria,
        stock_minimo=data.stock_minimo,
        costo_unitario=data.costo_unitario,
    )
    sync_stock_total(nuevo_insumo)
    db.add(nuevo_insumo)
    db.commit()
    db.refresh(nuevo_insumo)
    return _insumo_a_schema(nuevo_insumo)

@router.get("/insumos", response_model=list[Insumo], dependencies=_insumos_admin)
def listar_insumos(db: Session = Depends(get_db)):
    return [_insumo_a_schema(i) for i in db.query(InsumoModel).all()]

@router.get("/insumos/{id_insumo}", response_model=Insumo, dependencies=_insumos_admin)
def obtener_insumo(id_insumo: int, db: Session = Depends(get_db)):
    insumo = db.query(InsumoModel).filter(InsumoModel.id_insumo == id_insumo).first()
    if not insumo:
        raise RecursoNoEncontradoException("Insumo no encontrado")
    return _insumo_a_schema(insumo)

@router.put("/insumos/{id_insumo}", response_model=InsumoActualizado, dependencies=_insumos_admin)
def actualizar_insumo(id_insumo: int, data: InsumoUpdate, db: Session = Depends(get_db)):
    from app.services.inventario_service import sync_stock_total
    if not data.nombre or data.nombre.strip() == "":
        raise DatosInvalidosException("El nombre del insumo es requerido")
    
    if not data.unidad or data.unidad.strip() == "":
        raise DatosInvalidosException("La unidad del insumo es requerida")
    
    bodega, cafeteria = _stocks_desde_payload(data)
    if data.stock_minimo < 0 or bodega < 0 or cafeteria < 0:
        raise DatosInvalidosException("Stock no puede ser negativo")
    
    insumo = db.query(InsumoModel).filter(InsumoModel.id_insumo == id_insumo).first()
    if not insumo:
        raise RecursoNoEncontradoException("Insumo no encontrado")

    costo_anterior = float(insumo.costo_unitario or 0)
    costo_nuevo = float(data.costo_unitario or 0)
    
    insumo.nombre = data.nombre.strip()
    insumo.unidad = data.unidad.strip()
    insumo.stock_bodega = bodega
    insumo.stock_cafeteria = cafeteria
    insumo.stock_minimo = data.stock_minimo
    insumo.costo_unitario = data.costo_unitario
    sync_stock_total(insumo)
    db.commit()
    db.refresh(insumo)

    productos_actualizados = 0
    if costo_anterior != costo_nuevo:
        resultado = RecetaService.actualizar_precios_productos_por_configuracion(db)
        db.commit()
        productos_actualizados = resultado["productos_precio_actualizados"]

    base = _insumo_a_schema(insumo)
    return InsumoActualizado(
        **base.model_dump(),
        productos_precio_actualizados=productos_actualizados,
    )


@router.post(
    "/insumos/{id_insumo}/traspaso",
    response_model=Insumo,
    dependencies=_insumos_admin,
)
def traspaso_insumo_bodega_a_cafeteria(
    id_insumo: int,
    data: InsumoTraspasoRequest,
    db: Session = Depends(get_db),
):
    from app.services.inventario_service import traspaso_bodega_a_cafeteria

    insumo = db.query(InsumoModel).filter(InsumoModel.id_insumo == id_insumo).first()
    if not insumo:
        raise RecursoNoEncontradoException("Insumo no encontrado")
    traspaso_bodega_a_cafeteria(db, insumo, float(data.cantidad))
    db.commit()
    db.refresh(insumo)
    return _insumo_a_schema(insumo)


@router.delete("/insumos/{id_insumo}", dependencies=_insumos_admin)
def eliminar_insumo(id_insumo: int, db: Session = Depends(get_db)):
    insumo = db.query(InsumoModel).filter(InsumoModel.id_insumo == id_insumo).first()
    if not insumo:
        raise RecursoNoEncontradoException("Insumo no encontrado")
    
    db.delete(insumo)
    db.commit()
    return {"message": "Insumo eliminado correctamente"}
