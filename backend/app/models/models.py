from sqlalchemy import (
    Column,
    Integer,
    String,
    Numeric,
    DateTime,
    Date,
    Boolean,
    ForeignKey,
    Index,
    UniqueConstraint,
    CheckConstraint,
    text,
)
from datetime import datetime
from sqlalchemy.orm import relationship
from app.database import Base

# ============================
# CATEGORIAS
# ============================
class CategoriaModel(Base):
    __tablename__ = "categorias"

    id_categoria = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)

    productos = relationship("ProductoModel", back_populates="categoria")
    extras_enlazados = relationship(
        "CategoriaExtraModel",
        back_populates="categoria",
        cascade="all, delete-orphan",
    )


# ============================
# PRODUCTOS
# ============================
class ProductoModel(Base):
    __tablename__ = "productos"

    id_producto = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(150), nullable=False)
    id_categoria = Column(Integer, ForeignKey("categorias.id_categoria"), nullable=False)
    precio_venta = Column(Numeric(10, 2), nullable=False)
    activo = Column(Boolean, default=True)
    para_llevar = Column(Boolean, default=False)

    categoria = relationship("CategoriaModel", back_populates="productos")
    recetas = relationship("RecetaModel", back_populates="producto", cascade="all, delete")
    detalles = relationship("DetalleVentaModel", back_populates="producto")
    extras_enlazados = relationship(
        "ProductoExtraModel",
        back_populates="producto",
        cascade="all, delete-orphan",
    )


# ============================
# INSUMOS
# ============================
class InsumoModel(Base):
    __tablename__ = "insumos"

    id_insumo = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(150), nullable=False)
    unidad = Column(String(20), nullable=False)
    stock_bodega = Column(Numeric(12, 3), default=0)
    stock_cafeteria = Column(Numeric(12, 3), default=0)
    stock_actual = Column(Numeric(12, 3), default=0)  # total = bodega + cafetería
    stock_minimo = Column(Numeric(12, 3), default=0)
    costo_unitario = Column(Numeric(10, 4), default=0)

    receta_insumos = relationship("RecetaInsumoModel", back_populates="insumo")
    movimientos = relationship("MovimientoInventarioModel", back_populates="insumo")


# ============================
# RECETAS
# ============================
class RecetaModel(Base):
    __tablename__ = "recetas"

    id_receta = Column(Integer, primary_key=True, index=True)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False)
    nombre = Column(String(150), nullable=False)
    descripcion = Column(String(300), nullable=True)
    activo = Column(Boolean, default=True)
    costo_total = Column(Numeric(12, 4), default=0)

    producto = relationship("ProductoModel", back_populates="recetas")
    insumos = relationship("RecetaInsumoModel", back_populates="receta", cascade="all, delete")


class RecetaInsumoModel(Base):
    __tablename__ = "receta_insumos"

    id = Column(Integer, primary_key=True, index=True)
    id_receta = Column(Integer, ForeignKey("recetas.id_receta"))
    id_insumo = Column(Integer, ForeignKey("insumos.id_insumo"))
    cantidad = Column(Numeric(12, 3), nullable=False)

    receta = relationship("RecetaModel", back_populates="insumos")
    insumo = relationship("InsumoModel", back_populates="receta_insumos")


# ============================
# USUARIOS
# ============================
class UsuarioModel(Base):
    __tablename__ = "usuarios"

    id_usuario = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    usuario_login = Column(String(50), unique=True, nullable=False)
    hash_password = Column(String(255), nullable=False)
    rol = Column(String(30), nullable=False)
    modulos_json = Column(String(1000))  # JSON: ["/ventas", ...] null = defaults del rol
    activo = Column(Boolean, nullable=False, default=True)
    permisos_acciones_json = Column(String(2000))  # JSON: ["COBRAR_DESDE_COMANDERA"]

    ventas = relationship("VentaModel", back_populates="usuario")
    gastos = relationship("GastoModel", back_populates="usuario")
    cierres_caja = relationship("CierreCajaModel", back_populates="usuario")


# ============================
# VENTAS
# ============================
class VentaModel(Base):
    __tablename__ = "ventas"

    id_venta = Column(Integer, primary_key=True, index=True)
    fecha_hora = Column(DateTime, nullable=False)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    numero_mesa = Column(Integer, nullable=False, default=1)
    para_llevar = Column(Boolean, default=False)
    total = Column(Numeric(10, 2), nullable=False)
    forma_pago = Column(String(30), nullable=False)
    id_cliente = Column(Integer, ForeignKey("clientes.id_cliente"), nullable=True)
    puntos_generados = Column(Integer, nullable=False, default=0)
    origen_cobro = Column(String(20), nullable=True)
    id_sesion_caja = Column(Integer, ForeignKey("sesiones_caja.id_sesion_caja"), nullable=True, index=True)

    usuario = relationship("UsuarioModel", back_populates="ventas")
    cliente = relationship("ClienteModel", back_populates="ventas")
    detalles = relationship("DetalleVentaModel", back_populates="venta")
    sesion_caja = relationship("SesionCajaModel", back_populates="ventas")
    pagos = relationship("VentaPagoModel", back_populates="venta")


# ============================
# EXTRAS DE VENTA (catálogo propio, independiente de insumos)
# ============================
class ExtraVentaModel(Base):
    """Catálogo editable de extras; puede crearse a mano o copiando datos de un insumo."""

    __tablename__ = "extras_venta"

    id_extra = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(150), nullable=False)
    unidad = Column(String(20), nullable=True)
    cantidad = Column(Numeric(12, 3), nullable=False, default=1)
    costo_unitario = Column(Numeric(10, 4), nullable=False, default=0)
    usar_precio_manual = Column(Boolean, default=False)
    precio_personalizado = Column(Numeric(10, 2), nullable=True)
    precio = Column(Numeric(10, 2), nullable=False)
    tipo = Column(String(30), nullable=False, default="OTRO")
    activo = Column(Boolean, default=True)
    id_insumo_origen = Column(Integer, nullable=True)

    categorias = relationship("CategoriaExtraModel", back_populates="extra")
    productos = relationship("ProductoExtraModel", back_populates="extra", cascade="all, delete-orphan")


class ExtraTipoPosModel(Base):
    """Categorías para agrupar extras en el POS (Café, Leche, etc.)."""

    __tablename__ = "extra_tipos_pos"

    id_tipo = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(30), nullable=False, unique=True)
    etiqueta = Column(String(80), nullable=False)
    orden = Column(Integer, nullable=False, default=0)


class CategoriaExtraModel(Base):
    """Qué extras del catálogo aplican a cada categoría de producto."""
    __tablename__ = "categoria_extras"

    id = Column(Integer, primary_key=True, index=True)
    id_categoria = Column(Integer, ForeignKey("categorias.id_categoria"), nullable=False)
    id_extra = Column(Integer, ForeignKey("extras_venta.id_extra"), nullable=False)

    categoria = relationship("CategoriaModel", back_populates="extras_enlazados")
    extra = relationship("ExtraVentaModel", back_populates="categorias")


class ProductoExtraModel(Base):
    """Qué extras del catálogo aplican a cada producto."""
    __tablename__ = "producto_extras"

    id = Column(Integer, primary_key=True, index=True)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False)
    id_extra = Column(Integer, ForeignKey("extras_venta.id_extra"), nullable=False)

    producto = relationship("ProductoModel", back_populates="extras_enlazados")
    extra = relationship("ExtraVentaModel", back_populates="productos")


class DetalleVentaModel(Base):
    __tablename__ = "detalle_venta"

    id_detalle = Column(Integer, primary_key=True, index=True)
    id_venta = Column(Integer, ForeignKey("ventas.id_venta"), nullable=False)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False)
    cantidad = Column(Numeric(10, 2), nullable=False)
    precio_unitario = Column(Numeric(10, 2), nullable=False)
    subtotal = Column(Numeric(10, 2), nullable=False)
    extras_json = Column(String(500), nullable=True)
    id_promocion = Column(Integer, ForeignKey("promociones.id_promocion"), nullable=True)
    precio_original = Column(Numeric(10, 2), nullable=True)
    descuento_unitario = Column(Numeric(10, 2), nullable=True)
    costo_unitario_snapshot = Column(Numeric(10, 4), nullable=True)
    nombre_promocion = Column(String(150), nullable=True)
    tipo_promocion = Column(String(30), nullable=True)
    valor_promocion = Column(Numeric(10, 2), nullable=True)
    promocion_aplicaciones = Column(Integer, nullable=True)

    venta = relationship("VentaModel", back_populates="detalles")
    producto = relationship("ProductoModel", back_populates="detalles")
    promocion = relationship("PromocionModel", back_populates="detalles")


# ============================
# PROMOCIONES
# ============================
class PromocionModel(Base):
    __tablename__ = "promociones"

    id_promocion = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(150), nullable=False)
    descripcion = Column(String(300), nullable=True)
    tipo = Column(String(30), nullable=False)  # PORCENTAJE, PRECIO_FIJO, DOS_X_UNO
    valor = Column(Numeric(10, 2), nullable=False)
    activa = Column(Boolean, default=True)
    aplica_toda_tienda = Column(Boolean, default=False)
    fecha_inicio = Column(DateTime, nullable=True)
    fecha_fin = Column(DateTime, nullable=True)
    hora_inicio = Column(String(5), nullable=True)  # HH:MM
    hora_fin = Column(String(5), nullable=True)
    dias_semana = Column(String(20), nullable=True)  # ej. "0,1,2,3,4" lun-vie
    margen_minimo = Column(Numeric(5, 2), nullable=True)
    cantidad_requerida = Column(Integer, nullable=True, default=1)
    limite_usos_por_ticket = Column(Integer, nullable=True)
    acumulable = Column(Boolean, default=False)
    fecha_creacion = Column(DateTime, nullable=True)

    productos = relationship(
        "PromocionProductoModel", back_populates="promocion", cascade="all, delete-orphan"
    )
    categorias = relationship(
        "PromocionCategoriaModel", back_populates="promocion", cascade="all, delete-orphan"
    )
    detalles = relationship("DetalleVentaModel", back_populates="promocion")


class PromocionProductoModel(Base):
    __tablename__ = "promocion_productos"

    id = Column(Integer, primary_key=True, index=True)
    id_promocion = Column(Integer, ForeignKey("promociones.id_promocion"), nullable=False)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False)

    promocion = relationship("PromocionModel", back_populates="productos")
    producto = relationship("ProductoModel")


class PromocionCategoriaModel(Base):
    __tablename__ = "promocion_categorias"

    id = Column(Integer, primary_key=True, index=True)
    id_promocion = Column(Integer, ForeignKey("promociones.id_promocion"), nullable=False)
    id_categoria = Column(Integer, ForeignKey("categorias.id_categoria"), nullable=False)

    promocion = relationship("PromocionModel", back_populates="categorias")
    categoria = relationship("CategoriaModel")


# ============================
# MOVIMIENTOS INVENTARIO
# ============================
class MovimientoInventarioModel(Base):
    __tablename__ = "movimientos_inventario"

    id_movimiento = Column(Integer, primary_key=True, index=True)
    id_insumo = Column(Integer, ForeignKey("insumos.id_insumo"), nullable=False)
    tipo = Column(String(10), nullable=False)
    cantidad = Column(Numeric(12, 3), nullable=False)
    motivo = Column(String(30), nullable=False)
    referencia = Column(String(50))
    fecha_hora = Column(DateTime, nullable=False)

    insumo = relationship("InsumoModel", back_populates="movimientos")

class CompraModel(Base):
    __tablename__ = "compras"

    id_compra = Column(Integer, primary_key=True, index=True)
    fecha_hora = Column(DateTime, default=datetime.utcnow)
    proveedor = Column(String(100))
    total = Column(Numeric(10, 2))
    estado_pago = Column(String(20), nullable=False, default="PAGADO")
    id_cuenta_tesoreria = Column(Integer, nullable=True)


class DetalleCompraModel(Base):
    __tablename__ = "detalle_compra"

    id_detalle = Column(Integer, primary_key=True, index=True)
    id_compra = Column(Integer, ForeignKey("compras.id_compra"))
    id_insumo = Column(Integer, ForeignKey("insumos.id_insumo"))
    cantidad = Column(Numeric(10, 2))
    costo_unitario = Column(Numeric(10, 2))
    subtotal = Column(Numeric(10, 2))


# ============================
# CIERRE DE CAJA (por usuario / día)
# ============================
class CierreCajaModel(Base):
    __tablename__ = "cierres_caja"

    id_cierre = Column(Integer, primary_key=True, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False, index=True)
    fecha = Column(Date, nullable=False, index=True)
    num_ventas = Column(Integer, nullable=False, default=0)
    total_ventas = Column(Numeric(12, 2), nullable=False, default=0)
    total_efectivo = Column(Numeric(12, 2), nullable=False, default=0)
    total_tarjeta = Column(Numeric(12, 2), nullable=False, default=0)
    total_transferencia = Column(Numeric(12, 2), nullable=False, default=0)
    efectivo_contado = Column(Numeric(12, 2), nullable=False, default=0)
    diferencia = Column(Numeric(12, 2), nullable=False, default=0)
    notas = Column(String(500))
    fecha_hora_registro = Column(DateTime, nullable=False, default=datetime.utcnow)

    usuario = relationship("UsuarioModel", back_populates="cierres_caja")
    id_sesion_caja = Column(Integer, ForeignKey("sesiones_caja.id_sesion_caja"), nullable=True)


# ============================
# SESIÓN DE CAJA / TURNO
# ============================
class SesionCajaModel(Base):
    __tablename__ = "sesiones_caja"
    __table_args__ = (
        Index(
            "uq_sesion_caja_usuario_activa",
            "id_usuario",
            unique=True,
            sqlite_where=text("estado IN ('ABIERTA', 'EN_ARQUEO')"),
            postgresql_where=text("estado IN ('ABIERTA', 'EN_ARQUEO')"),
        ),
        Index(
            "uq_sesion_caja_terminal_activa",
            "terminal",
            unique=True,
            sqlite_where=text("estado IN ('ABIERTA', 'EN_ARQUEO')"),
            postgresql_where=text("estado IN ('ABIERTA', 'EN_ARQUEO')"),
        ),
        UniqueConstraint("operation_id", name="uq_sesion_caja_operation_id"),
    )

    id_sesion_caja = Column(Integer, primary_key=True, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False, index=True)
    terminal = Column(String(40), nullable=False, index=True)
    estado = Column(String(30), nullable=False, default="ABIERTA", index=True)
    fondo_inicial = Column(Numeric(12, 2), nullable=False, default=0)
    observacion_apertura = Column(String(500))
    fecha_apertura = Column(DateTime, nullable=False)
    fecha_inicio_arqueo = Column(DateTime, nullable=True)
    fecha_cierre = Column(DateTime, nullable=True)
    id_usuario_cierre = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
    esperado_efectivo = Column(Numeric(12, 2), nullable=True)
    esperado_transferencia = Column(Numeric(12, 2), nullable=True)
    esperado_tarjeta = Column(Numeric(12, 2), nullable=True)
    declarado_efectivo = Column(Numeric(12, 2), nullable=True)
    declarado_transferencia = Column(Numeric(12, 2), nullable=True)
    declarado_tarjeta = Column(Numeric(12, 2), nullable=True)
    diferencia_efectivo = Column(Numeric(12, 2), nullable=True)
    diferencia_transferencia = Column(Numeric(12, 2), nullable=True)
    diferencia_tarjeta = Column(Numeric(12, 2), nullable=True)
    ventas_total = Column(Numeric(12, 2), nullable=True)
    num_ventas = Column(Integer, nullable=True)
    ref_terminal = Column(String(80), nullable=True)
    lote_terminal = Column(String(80), nullable=True)
    ref_transferencia = Column(String(80), nullable=True)
    observacion_cierre = Column(String(500), nullable=True)
    id_usuario_revision = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
    fecha_revision = Column(DateTime, nullable=True)
    motivo_anulacion = Column(String(500), nullable=True)
    forzado = Column(Boolean, nullable=False, default=False)
    operation_id = Column(String(64), nullable=False)
    captura_directa = Column(Boolean, nullable=False, default=False)

    usuario = relationship("UsuarioModel", foreign_keys=[id_usuario])
    ventas = relationship("VentaModel", back_populates="sesion_caja")
    movimientos = relationship("MovimientoCajaModel", back_populates="sesion")
    denominaciones = relationship("ArqueoDenominacionModel", back_populates="sesion")


class MovimientoCajaModel(Base):
    __tablename__ = "movimientos_caja"
    __table_args__ = (
        UniqueConstraint("operation_id", name="uq_movimiento_caja_operation_id"),
        UniqueConstraint("id_gasto", name="uq_movimiento_caja_gasto"),
    )

    id_movimiento = Column(Integer, primary_key=True, index=True)
    id_sesion_caja = Column(Integer, ForeignKey("sesiones_caja.id_sesion_caja"), nullable=False, index=True)
    tipo = Column(String(30), nullable=False)
    importe = Column(Numeric(12, 2), nullable=False)
    metodo = Column(String(30), nullable=False, default="EFECTIVO")
    motivo = Column(String(200), nullable=False)
    referencia = Column(String(80), nullable=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    fecha_hora = Column(DateTime, nullable=False)
    estado = Column(String(20), nullable=False, default="ACTIVO")
    id_movimiento_reverso = Column(Integer, ForeignKey("movimientos_caja.id_movimiento"), nullable=True)
    id_gasto = Column(Integer, ForeignKey("gastos.id_gasto"), nullable=True)
    operation_id = Column(String(64), nullable=False)

    sesion = relationship("SesionCajaModel", back_populates="movimientos")


class ArqueoDenominacionModel(Base):
    __tablename__ = "arqueo_denominaciones"
    __table_args__ = (
        UniqueConstraint("id_sesion_caja", "codigo", name="uq_arqueo_sesion_codigo"),
    )

    id_denominacion = Column(Integer, primary_key=True)
    id_sesion_caja = Column(Integer, ForeignKey("sesiones_caja.id_sesion_caja"), nullable=False, index=True)
    codigo = Column(String(10), nullable=False)
    valor = Column(Numeric(10, 2), nullable=False)
    cantidad = Column(Integer, nullable=False, default=0)

    sesion = relationship("SesionCajaModel", back_populates="denominaciones")


class VentaPagoModel(Base):
    """Un componente PUNTOS y, si queda remanente, un solo componente monetario."""

    __tablename__ = "venta_pagos"
    __table_args__ = (
        UniqueConstraint("operation_id", name="uq_venta_pago_operation_id"),
        CheckConstraint(
            "(metodo = 'PUNTOS' AND importe_monetario = 0 AND cantidad_puntos > 0 "
            "AND equivalencia_puntos > 0) OR "
            "(metodo <> 'PUNTOS' AND importe_monetario >= 0 "
            "AND COALESCE(cantidad_puntos, 0) = 0 AND COALESCE(equivalencia_puntos, 0) = 0)",
            name="ck_venta_pago_componente",
        ),
        Index(
            "uq_venta_pago_un_puntos",
            "id_venta",
            unique=True,
            sqlite_where=text("metodo = 'PUNTOS'"),
            postgresql_where=text("metodo = 'PUNTOS'"),
        ),
        Index(
            "uq_venta_pago_un_monetario",
            "id_venta",
            unique=True,
            sqlite_where=text("metodo <> 'PUNTOS'"),
            postgresql_where=text("metodo <> 'PUNTOS'"),
        ),
    )

    id_pago = Column(Integer, primary_key=True)
    id_venta = Column(Integer, ForeignKey("ventas.id_venta"), nullable=False, index=True)
    metodo = Column(String(30), nullable=False)
    importe_monetario = Column(Numeric(12, 2), nullable=False)
    cantidad_puntos = Column(Integer, nullable=True)
    equivalencia_puntos = Column(Numeric(12, 2), nullable=True)
    referencia = Column(String(80), nullable=True)
    fecha_hora = Column(DateTime, nullable=False)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    id_sesion_caja = Column(Integer, ForeignKey("sesiones_caja.id_sesion_caja"), nullable=True)
    operation_id = Column(String(80), nullable=False)

    venta = relationship("VentaModel", back_populates="pagos")


# ============================
# GASTOS DEL DÍA
# ============================
class GastoModel(Base):
    __tablename__ = "gastos"

    id_gasto = Column(Integer, primary_key=True, index=True)
    descripcion = Column(String(300), nullable=False)
    monto = Column(Numeric(10, 2), nullable=False)
    fecha_hora = Column(DateTime, nullable=False, default=datetime.utcnow)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    estado_pago = Column(String(20), nullable=False, default="PAGADO")
    clasificacion = Column(String(40), nullable=False, default="GASTO_OPERATIVO")
    id_cuenta_tesoreria = Column(Integer, nullable=True)

    usuario = relationship("UsuarioModel", back_populates="gastos")


# ============================
# CONFIGURACIÓN
# ============================
class ConfiguracionModel(Base):
    __tablename__ = "configuracion"

    id_configuracion = Column(Integer, primary_key=True, index=True)
    margen_ganancia = Column(Numeric(5, 2), default=15.0)  # Porcentaje de margen
    gastos_fijos = Column(Numeric(12, 2), default=1000.0)  # Gastos fijos mensuales
    mesas_json = Column(String(500))  # JSON: [1, 2, 3, ...] mesas de servicio
    tolerancia_efectivo = Column(Numeric(10, 2), nullable=False, default=5)
    fecha_actualizacion = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Configuracion margen={self.margen_ganancia}% gastos={self.gastos_fijos}>"


# ============================
# PEDIDOS / COMANDERA (mesa abierta)
# ============================
class PedidoModel(Base):
    __tablename__ = "pedidos"
    __table_args__ = (
        Index(
            "uq_pedidos_abierto_mesa",
            "numero_mesa",
            "para_llevar",
            unique=True,
            sqlite_where=text("estado = 'ABIERTO'"),
            postgresql_where=text("estado = 'ABIERTO'"),
        ),
    )

    id_pedido = Column(Integer, primary_key=True, index=True)
    numero_mesa = Column(Integer, nullable=False, index=True)
    para_llevar = Column(Boolean, default=False, index=True)
    estado = Column(String(20), nullable=False, default="ABIERTO")  # ABIERTO, COBRADO, CANCELADO
    id_cliente = Column(Integer, ForeignKey("clientes.id_cliente"), nullable=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    id_venta = Column(Integer, ForeignKey("ventas.id_venta"), nullable=True)
    fecha_apertura = Column(DateTime, nullable=False, default=datetime.utcnow)
    fecha_cierre = Column(DateTime, nullable=True)

    cliente = relationship("ClienteModel")
    detalles = relationship(
        "DetallePedidoModel", back_populates="pedido", cascade="all, delete-orphan"
    )


class DetallePedidoModel(Base):
    __tablename__ = "detalle_pedido"

    id_detalle_pedido = Column(Integer, primary_key=True, index=True)
    id_pedido = Column(Integer, ForeignKey("pedidos.id_pedido"), nullable=False)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False)
    nombre_producto = Column(String(150), nullable=False)
    cantidad = Column(Numeric(10, 2), nullable=False)
    cantidad_lista = Column(Numeric(10, 2), nullable=False, default=0)
    precio_unitario = Column(Numeric(10, 2), nullable=False)
    precio_original = Column(Numeric(10, 2), nullable=True)
    descuento_unitario = Column(Numeric(10, 2), nullable=True)
    id_promocion = Column(Integer, ForeignKey("promociones.id_promocion"), nullable=True)
    nombre_promocion = Column(String(150), nullable=True)
    sin_promocion = Column(Boolean, nullable=True)
    subtotal = Column(Numeric(10, 2), nullable=True)
    extras_json = Column(String(500), nullable=True)
    en_comanda = Column(Boolean, default=True)
    fecha_envio_comanda = Column(DateTime, nullable=True)
    fecha_listo_comanda = Column(DateTime, nullable=True)
    line_key = Column(String(120), nullable=False)
    comentario = Column(String(300), nullable=True)
    estado_linea = Column(String(20), nullable=False, default="ACTIVA")
    cantidad_cancelada = Column(Numeric(10, 2), nullable=False, default=0)

    pedido = relationship("PedidoModel", back_populates="detalles")
    producto = relationship("ProductoModel")


class PedidoOperacionModel(Base):
    """Idempotencia de agregado. operation_id único; replay solo si coincide la huella."""

    __tablename__ = "pedido_operaciones"
    __table_args__ = (UniqueConstraint("operation_id", name="uq_pedido_operaciones_operation_id"),)

    id_operacion = Column(Integer, primary_key=True, index=True)
    operation_id = Column(String(64), nullable=False)
    id_pedido = Column(Integer, ForeignKey("pedidos.id_pedido"), nullable=False)
    tipo = Column(String(20), nullable=False, default="linea")
    payload_hash = Column(String(64), nullable=False, default="")
    id_detalle_pedido = Column(Integer, ForeignKey("detalle_pedido.id_detalle_pedido"), nullable=True)
    detalle_ids_json = Column(String(500), nullable=True)
    fecha = Column(DateTime, nullable=False, default=datetime.utcnow)

    pedido = relationship("PedidoModel")


class PedidoCancelacionModel(Base):
    """Historial de cancelación/corrección de líneas enviadas a comandera."""

    __tablename__ = "pedido_cancelaciones"

    id_cancelacion = Column(Integer, primary_key=True, index=True)
    id_pedido = Column(Integer, ForeignKey("pedidos.id_pedido"), nullable=False, index=True)
    id_detalle_pedido = Column(
        Integer, ForeignKey("detalle_pedido.id_detalle_pedido"), nullable=False, index=True
    )
    cantidad = Column(Numeric(10, 2), nullable=False)
    cantidad_anterior = Column(Numeric(10, 2), nullable=False)
    cantidad_nueva = Column(Numeric(10, 2), nullable=False)
    motivo = Column(String(80), nullable=False)
    motivo_detalle = Column(String(300), nullable=True)
    estado_anterior = Column(String(20), nullable=False)
    estado_nuevo = Column(String(20), nullable=False)
    aviso = Column(String(40), nullable=False)
    aviso_texto = Column(String(80), nullable=False)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    fecha_hora = Column(DateTime, nullable=False, default=datetime.utcnow)
    vista_comandera = Column(Boolean, nullable=False, default=False)
    fecha_vista = Column(DateTime, nullable=True)
    id_usuario_vista = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)

    pedido = relationship("PedidoModel")
    detalle = relationship("DetallePedidoModel")


# ============================
# FIDELIDAD — CLIENTES
# ============================
class ClienteModel(Base):
    __tablename__ = "clientes"

    id_cliente = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(150), nullable=False)
    telefono = Column(String(20), nullable=False, unique=True, index=True)
    codigo_fidelidad = Column(String(20), nullable=False, unique=True, index=True)
    puntos_saldo = Column(Integer, nullable=False, default=0)
    activo = Column(Boolean, default=True)
    fecha_alta = Column(DateTime, nullable=False, default=datetime.utcnow)

    ventas = relationship("VentaModel", back_populates="cliente")
    movimientos = relationship(
        "FidelidadMovimientoModel", back_populates="cliente", cascade="all, delete-orphan"
    )


class FidelidadMovimientoModel(Base):
    __tablename__ = "fidelidad_movimientos"
    __table_args__ = (
        Index("ix_fidelidad_movimientos_id_cliente", "id_cliente"),
        Index("ix_fidelidad_movimientos_id_venta", "id_venta"),
        Index(
            "uq_fidelidad_venta_tipo",
            "id_venta",
            "tipo",
            unique=True,
            sqlite_where=text("id_venta IS NOT NULL AND tipo IN ('REDENCION', 'ACUMULACION')"),
            postgresql_where=text("id_venta IS NOT NULL AND tipo IN ('REDENCION', 'ACUMULACION')"),
        ),
    )

    id_movimiento = Column(Integer, primary_key=True, index=True)
    id_cliente = Column(Integer, ForeignKey("clientes.id_cliente"), nullable=False)
    tipo = Column(String(30), nullable=False)  # REDENCION, ACUMULACION, AJUSTE, REVERSO
    puntos = Column(Integer, nullable=False)
    saldo_despues = Column(Integer, nullable=False)
    id_venta = Column(Integer, ForeignKey("ventas.id_venta"), nullable=True)
    notas = Column(String(300), nullable=True)
    fecha_hora = Column(DateTime, nullable=False, default=datetime.utcnow)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)

    cliente = relationship("ClienteModel", back_populates="movimientos")


class CobroOperacionModel(Base):
    """Idempotencia del cobro. La misma clave y la misma huella repiten la venta."""

    __tablename__ = "cobro_operaciones"
    __table_args__ = (UniqueConstraint("operation_id", name="uq_cobro_operaciones_operation_id"),)

    id_operacion = Column(Integer, primary_key=True)
    operation_id = Column(String(64), nullable=False)
    payload_hash = Column(String(64), nullable=False)
    id_pedido = Column(Integer, ForeignKey("pedidos.id_pedido"), nullable=True)
    id_venta = Column(Integer, ForeignKey("ventas.id_venta"), nullable=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    saldo_anterior = Column(Integer, nullable=True)
    saldo_final = Column(Integer, nullable=True)
    fecha = Column(DateTime, nullable=False, default=datetime.utcnow)


class FidelidadConfigModel(Base):
    __tablename__ = "fidelidad_config"

    id = Column(Integer, primary_key=True, index=True)
    pesos_por_punto = Column(Numeric(10, 2), nullable=False, default=10.0)
    minimo_compra_acumular = Column(Numeric(10, 2), nullable=False, default=0)
    fecha_actualizacion = Column(DateTime, default=datetime.utcnow)


class AuditoriaModel(Base):
    __tablename__ = "auditoria"

    id_auditoria = Column(Integer, primary_key=True, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True, index=True)
    usuario_login_intentado = Column(String(80), nullable=True, index=True)
    accion = Column(String(40), nullable=False, index=True)
    entidad = Column(String(40), nullable=True)
    entidad_id = Column(Integer, nullable=True)
    detalles_json = Column(String(2000), nullable=True)
    origen = Column(String(40), nullable=True)
    fecha_hora = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    ip = Column(String(64), nullable=True)
    user_agent = Column(String(300), nullable=True)


class CuentaTesoreriaModel(Base):
    __tablename__ = "cuentas_tesoreria"

    id_cuenta = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(40), nullable=False, unique=True)
    nombre = Column(String(120), nullable=False)
    tipo = Column(String(20), nullable=False)
    moneda = Column(String(3), nullable=False, default="MXN")
    activa = Column(Boolean, nullable=False, default=True)
    es_sistema = Column(Boolean, nullable=False, default=False)
    fecha_creacion = Column(DateTime, nullable=False, default=datetime.utcnow)


class OperacionTesoreriaModel(Base):
    __tablename__ = "operaciones_tesoreria"
    __table_args__ = (
        UniqueConstraint("operation_id", name="uq_operacion_tesoreria_operation_id"),
    )

    id_operacion = Column(Integer, primary_key=True, index=True)
    operation_id = Column(String(80), nullable=False)
    payload_hash = Column(String(64), nullable=False)
    tipo = Column(String(40), nullable=False, index=True)
    estado = Column(String(20), nullable=False, default="CONFIRMADA")
    fecha_operacion = Column(DateTime, nullable=False, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    origen_tipo = Column(String(40), nullable=True, index=True)
    origen_id = Column(Integer, nullable=True)
    referencia = Column(String(80), nullable=True)
    concepto = Column(String(200), nullable=False)
    observacion = Column(String(500), nullable=True)
    id_operacion_revertida = Column(Integer, ForeignKey("operaciones_tesoreria.id_operacion"), nullable=True)
    fecha_creacion = Column(DateTime, nullable=False, default=datetime.utcnow)

    movimientos = relationship("MovimientoTesoreriaModel", back_populates="operacion")


class MovimientoTesoreriaModel(Base):
    __tablename__ = "movimientos_tesoreria"

    id_movimiento = Column(Integer, primary_key=True, index=True)
    id_operacion = Column(Integer, ForeignKey("operaciones_tesoreria.id_operacion"), nullable=False, index=True)
    id_cuenta = Column(Integer, ForeignKey("cuentas_tesoreria.id_cuenta"), nullable=False, index=True)
    direccion = Column(String(10), nullable=False)
    importe = Column(Numeric(12, 2), nullable=False)
    fecha_creacion = Column(DateTime, nullable=False, default=datetime.utcnow)

    operacion = relationship("OperacionTesoreriaModel", back_populates="movimientos")
    cuenta = relationship("CuentaTesoreriaModel")


class ActivacionTesoreriaModel(Base):
    __tablename__ = "activacion_tesoreria"

    id_activacion = Column(Integer, primary_key=True)
    fecha_corte = Column(DateTime, nullable=False)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    fecha_confirmacion = Column(DateTime, nullable=False)
    estado = Column(String(20), nullable=False, default="ACTIVA")
    efectivo_cafeteria = Column(Numeric(12, 2), nullable=False)
    efectivo_casa = Column(Numeric(12, 2), nullable=False)
    saldo_banco = Column(Numeric(12, 2), nullable=False)
    observacion = Column(String(500), nullable=True)
    unica = Column(Integer, nullable=False, default=1, unique=True)


class ConciliacionTesoreriaModel(Base):
    __tablename__ = "conciliaciones_tesoreria"

    id_conciliacion = Column(Integer, primary_key=True, index=True)
    id_cuenta = Column(Integer, ForeignKey("cuentas_tesoreria.id_cuenta"), nullable=False, index=True)
    saldo_sistema = Column(Numeric(12, 2), nullable=False)
    saldo_fisico = Column(Numeric(12, 2), nullable=False)
    diferencia = Column(Numeric(12, 2), nullable=False)
    observacion = Column(String(500), nullable=True)
    estado = Column(String(20), nullable=False, default="PENDIENTE")
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    id_usuario_revision = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
    fecha_creacion = Column(DateTime, nullable=False, default=datetime.utcnow)
    fecha_revision = Column(DateTime, nullable=True)
    id_operacion_ajuste = Column(Integer, ForeignKey("operaciones_tesoreria.id_operacion"), nullable=True)

    cuenta = relationship("CuentaTesoreriaModel")


class LoginBloqueoModel(Base):
    __tablename__ = "login_bloqueos"
    __table_args__ = (UniqueConstraint("usuario_login", "ip", name="uq_login_bloqueos_usuario_ip"),)

    id = Column(Integer, primary_key=True, index=True)
    usuario_login = Column(String(80), nullable=False)
    ip = Column(String(64), nullable=False, default="")
    intentos = Column(Integer, nullable=False, default=0)
    bloqueado_hasta = Column(DateTime, nullable=True)
    actualizado = Column(DateTime, nullable=False, default=datetime.utcnow)
