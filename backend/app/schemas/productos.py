from pydantic import BaseModel
from typing import Optional

#Categgoria

class Categoriabase(BaseModel):
    nombre: str

class CategoriaCreate(Categoriabase):
    pass

class CategoriaUpdate(Categoriabase):
    pass

class Categoria(Categoriabase):
    id_categoria: int

    class Config:
        from_attributes = True

#Productos

class ProductoBase(BaseModel):
    nombre: str
    id_categoria: int
    precio_venta: float
    activo: Optional[bool] = True
    para_llevar: Optional[bool] = False

class ProductoCreate(ProductoBase):
    pass

class ProductoUpdate(ProductoBase):
    pass

class Producto(ProductoBase):
    id_producto: int
    toque_directo_ventas: Optional[bool] = None

    class Config:
        from_attributes = True


class ParaLlevarConfigUpdate(BaseModel):
    ids_productos: list[int] = []

#Onsumo
class InsumoBase(BaseModel):
    nombre: str
    unidad: str
    stock_bodega: float = 0
    stock_cafeteria: float = 0
    stock_actual: float = 0
    stock_minimo: float = 0
    costo_unitario: Optional[float] = None

class InsumoCreate(InsumoBase):
    pass

class InsumoUpdate(InsumoBase):
    pass

class Insumo(InsumoBase):
    id_insumo: int

    class Config:
        from_attributes = True


class InsumoTraspasoRequest(BaseModel):
    cantidad: float


class InsumoActualizado(Insumo):
    productos_precio_actualizados: int = 0
