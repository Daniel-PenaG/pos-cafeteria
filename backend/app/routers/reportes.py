from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, extract, and_
from datetime import date
from typing import Optional

from app.database import get_db
from app.models.models import (
    VentaModel,
    DetalleVentaModel,
    ProductoModel,
    CategoriaModel,
    RecetaModel,
    RecetaInsumoModel,
    InsumoModel,
    DetallePedidoModel,
    GastoModel,
    PedidoModel,
    UsuarioModel,
    ClienteModel,
)
from app.services.comanda_tiempo_service import formatear_duracion, segundos_entre
from app.utils.deps import get_current_user, require_admin
from app.utils.permisos import require_module
from app.constants.roles import ADMIN, normalizar_rol
from app.utils.timezone_mx import (
    today_mx,
    bounds_utc_naive_for_mx_date,
    filtro_dia_mx,
    filtro_mes_mx,
    filtro_anio_mx,
    filtro_rango_mx,
    isoformat_utc,
    fecha_mx_desde_utc_naive,
)
from app.utils.forma_pago import _componentes_monetarios, etiqueta_forma_pago
from app.services.pago_reporte_service import desglose_pagos_periodo
from app.services.reporte_ventas_service import (
    resumen_ventas_dia,
    resumen_ventas_rango,
    comparar_periodos_ventas,
    enriquecer_resumen_mes_anio,
    analisis_temporal_periodo,
    _analisis_temporal_vacio,
    rango_fechas_mes,
    _desglose_diario,
    _productos_vendidos,
)

_admin_reportes = [Depends(require_admin), Depends(require_module("/reportes"))]
_admin_cuentas = [Depends(require_admin), Depends(require_module("/cuentas-cajero"))]

router = APIRouter(
    prefix="/reportes",
    tags=["Reportes"],
)

MESES = [
    "", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]


def _filtro_fecha_hora_mx(column, d: date):
    """Registros cuyo timestamp cae en el día calendario de México."""
    inicio, fin = bounds_utc_naive_for_mx_date(d)
    return column >= inicio, column <= fin


def _productos_ranking(db: Session, filtro, orden: str = "cantidad"):
    query = (
        db.query(
            DetalleVentaModel.id_producto,
            func.sum(DetalleVentaModel.cantidad).label("cantidad"),
            func.sum(DetalleVentaModel.subtotal).label("subtotal"),
        )
        .join(VentaModel, VentaModel.id_venta == DetalleVentaModel.id_venta)
        .filter(filtro)
        .group_by(DetalleVentaModel.id_producto)
    )
    if orden == "subtotal":
        query = query.order_by(
            func.sum(DetalleVentaModel.subtotal).desc(),
            func.sum(DetalleVentaModel.cantidad).desc(),
        )
    else:
        query = query.order_by(
            func.sum(DetalleVentaModel.cantidad).desc(),
            func.sum(DetalleVentaModel.subtotal).desc(),
        )

    detalles = query.all()
    if not detalles:
        return [], 0, 0

    total_cantidad = sum(float(d.cantidad) for d in detalles)
    total_subtotal = sum(float(d.subtotal) for d in detalles)

    ids_producto = [d.id_producto for d in detalles]
    productos_map = {
        p.id_producto: p
        for p in db.query(ProductoModel).filter(ProductoModel.id_producto.in_(ids_producto)).all()
    }
    cat_ids = {p.id_categoria for p in productos_map.values() if p.id_categoria}
    categorias_map = {
        c.id_categoria: c
        for c in db.query(CategoriaModel).filter(CategoriaModel.id_categoria.in_(cat_ids)).all()
    } if cat_ids else {}

    ranking = []
    for pos, d in enumerate(detalles, start=1):
        producto = productos_map.get(d.id_producto)
        if not producto:
            continue

        categoria = categorias_map.get(producto.id_categoria)
        cant = float(d.cantidad)
        sub = float(d.subtotal)
        pct_base = total_subtotal if orden == "subtotal" else total_cantidad
        pct_val = sub if orden == "subtotal" else cant

        ranking.append({
            "posicion": pos,
            "id_producto": producto.id_producto,
            "nombre": producto.nombre,
            "categoria": categoria.nombre if categoria else None,
            "cantidad": cant,
            "subtotal": sub,
            "porcentaje": round((pct_val / pct_base * 100) if pct_base else 0, 1),
        })

    return ranking, total_cantidad, total_subtotal


def _tiempo_comanda_desde_lineas(lineas: list) -> dict:
    """Duración desde envío a comanda hasta que todas las líneas quedan listas."""
    if not lineas:
        return {
            "estado": "no_aplica",
            "segundos": None,
            "texto": "—",
            "inicio": None,
            "fin": None,
        }

    inicios = [l.fecha_envio_comanda for l in lineas if l.fecha_envio_comanda]
    fines = [l.fecha_listo_comanda for l in lineas if l.fecha_listo_comanda]
    pendientes = any(l.fecha_listo_comanda is None for l in lineas)

    if pendientes or not inicios:
        return {
            "estado": "en_preparacion",
            "segundos": None,
            "texto": "En preparación",
            "inicio": min(inicios).isoformat() if inicios else None,
            "fin": None,
        }

    inicio = min(inicios)
    fin = max(fines)
    seg = segundos_entre(inicio, fin) or 0
    return {
        "estado": "completada",
        "segundos": seg,
        "texto": formatear_duracion(seg),
        "inicio": inicio.isoformat(),
        "fin": fin.isoformat(),
    }


def _tiempo_comanda_pedido(db: Session, pedido_id: int) -> dict:
    lineas = (
        db.query(DetallePedidoModel)
        .filter(
            DetallePedidoModel.id_pedido == pedido_id,
            DetallePedidoModel.en_comanda == True,
            DetallePedidoModel.fecha_envio_comanda.isnot(None),
        )
        .all()
    )
    return _tiempo_comanda_desde_lineas(lineas)


def _comanda_map_por_pedidos(db: Session, pedido_ids: list[int]) -> dict[int, dict]:
    if not pedido_ids:
        return {}
    lineas = (
        db.query(DetallePedidoModel)
        .filter(
            DetallePedidoModel.id_pedido.in_(pedido_ids),
            DetallePedidoModel.en_comanda == True,
            DetallePedidoModel.fecha_envio_comanda.isnot(None),
        )
        .all()
    )
    por_pedido: dict[int, list] = {}
    for linea in lineas:
        por_pedido.setdefault(linea.id_pedido, []).append(linea)
    return {pid: _tiempo_comanda_desde_lineas(grupo) for pid, grupo in por_pedido.items()}


def _mesa_label_venta(venta: VentaModel) -> str:
    if venta.para_llevar or venta.numero_mesa == 99:
        return "Para llevar"
    return f"Mesa {venta.numero_mesa}"


# ============================
# REPORTE DE VENTAS POR DÍA
# ============================
@router.get("/ventas-dia", dependencies=_admin_reportes)
def ventas_por_dia(fecha: date, db: Session = Depends(get_db)):
    return resumen_ventas_dia(db, fecha)


@router.get("/ventas-rango", dependencies=_admin_reportes)
def ventas_por_rango(
    fecha_inicio: date,
    fecha_fin: date,
    db: Session = Depends(get_db),
):
    if fecha_fin < fecha_inicio:
        raise HTTPException(status_code=400, detail="fecha_fin debe ser posterior o igual a fecha_inicio")
    return resumen_ventas_rango(db, fecha_inicio, fecha_fin)


@router.get("/ventas-comparar", dependencies=_admin_reportes)
def ventas_comparar_periodos(
    fecha_inicio_a: date,
    fecha_fin_a: date,
    fecha_inicio_b: date,
    fecha_fin_b: date,
    db: Session = Depends(get_db),
):
    if fecha_fin_a < fecha_inicio_a or fecha_fin_b < fecha_inicio_b:
        raise HTTPException(status_code=400, detail="Rango de fechas inválido")
    return comparar_periodos_ventas(
        db, fecha_inicio_a, fecha_fin_a, fecha_inicio_b, fecha_fin_b
    )


# ============================
# CUENTAS POR CAJERO (DÍA)
# ============================
@router.get("/cuentas-por-cajero", dependencies=_admin_cuentas)
def cuentas_por_cajero(fecha: date, db: Session = Depends(get_db)):
    ventas = (
        db.query(VentaModel, UsuarioModel, ClienteModel)
        .join(UsuarioModel, UsuarioModel.id_usuario == VentaModel.id_usuario)
        .outerjoin(ClienteModel, ClienteModel.id_cliente == VentaModel.id_cliente)
        .filter(*filtro_dia_mx(VentaModel.fecha_hora, fecha))
        .order_by(VentaModel.fecha_hora)
        .all()
    )

    if not ventas:
        return {
            "fecha": fecha,
            "total_dia": 0,
            "numero_ventas": 0,
            "numero_cajeros": 0,
            "por_cajero": [],
        }

    total_dia = sum(float(v.total) for v, _, _ in ventas)
    por_usuario = {}

    for venta, usuario, cliente in ventas:
        uid = usuario.id_usuario
        if uid not in por_usuario:
            por_usuario[uid] = {
                "id_usuario": uid,
                "nombre": usuario.nombre,
                "usuario_login": usuario.usuario_login,
                "rol": normalizar_rol(usuario.rol),
                "numero_ventas": 0,
                "total": 0.0,
                "total_efectivo": 0.0,
                "total_transferencia": 0.0,
                "total_tarjeta": 0.0,
                "num_efectivo": 0,
                "num_transferencia": 0,
                "num_tarjeta": 0,
                "ventas": [],
            }

        entry = por_usuario[uid]
        entry["numero_ventas"] += 1
        entry["total"] += float(venta.total)

        vistos = set()
        for fp, monto in _componentes_monetarios(venta):
            if fp == "EFECTIVO":
                entry["total_efectivo"] += monto
            elif fp == "TRANSFERENCIA":
                entry["total_transferencia"] += monto
            elif fp == "TARJETA":
                entry["total_tarjeta"] += monto
            else:
                continue
            if fp not in vistos and monto > 0:
                entry[f"num_{fp.lower()}"] += 1
                vistos.add(fp)

        if venta.para_llevar or venta.numero_mesa == 99:
            mesa_label = "Para llevar"
        else:
            mesa_label = f"Mesa {venta.numero_mesa}"

        entry["ventas"].append({
            "id_venta": venta.id_venta,
            "fecha_hora": isoformat_utc(venta.fecha_hora),
            "numero_mesa": venta.numero_mesa,
            "mesa_label": mesa_label,
            "para_llevar": bool(venta.para_llevar),
            "total": float(venta.total),
            "forma_pago": venta.forma_pago,
            "forma_pago_label": etiqueta_forma_pago(venta.forma_pago),
            "cliente_nombre": cliente.nombre if cliente else None,
            "puntos_generados": int(venta.puntos_generados or 0),
        })

    por_cajero = sorted(por_usuario.values(), key=lambda x: -x["total"])
    for cajero in por_cajero:
        cajero["total_efectivo"] = round(cajero["total_efectivo"], 2)
        cajero["total_transferencia"] = round(cajero["total_transferencia"], 2)
        cajero["total_tarjeta"] = round(cajero["total_tarjeta"], 2)
        cajero["total"] = round(cajero["total"], 2)
        cajero["porcentaje_dia"] = round(
            (cajero["total"] / total_dia * 100) if total_dia else 0,
            1,
        )
        cajero["ventas"].sort(key=lambda v: v["fecha_hora"], reverse=True)

    return {
        "fecha": fecha,
        "total_dia": total_dia,
        "numero_ventas": len(ventas),
        "numero_cajeros": len(por_cajero),
        "por_cajero": por_cajero,
    }


@router.get("/desglose-pagos", dependencies=_admin_reportes)
def reporte_desglose_pagos(
    fecha_inicio: date,
    fecha_fin: date,
    db: Session = Depends(get_db),
):
    if fecha_fin < fecha_inicio:
        raise HTTPException(status_code=400, detail="Rango de fechas inválido")
    return desglose_pagos_periodo(db, fecha_inicio, fecha_fin)


# ============================
# REPORTE DE VENTAS POR MES
# ============================
@router.get("/ventas-mes", dependencies=_admin_reportes)
def ventas_por_mes(anio: int, mes: int, db: Session = Depends(get_db)):
    if mes < 1 or mes > 12:
        raise HTTPException(status_code=400, detail="Mes inválido")

    ventas = (
        db.query(VentaModel)
        .filter(*filtro_mes_mx(VentaModel.fecha_hora, anio, mes))
        .all()
    )

    total_mes = sum(float(v.total) for v in ventas)
    venta_ids = [v.id_venta for v in ventas]
    metricas = enriquecer_resumen_mes_anio(db, ventas, venta_ids)
    desglose_dias = _desglose_diario(db, ventas)
    inicio_mes, fin_mes = rango_fechas_mes(anio, mes)
    if ventas:
        temporal = analisis_temporal_periodo(db, ventas, inicio_mes, fin_mes)
    else:
        temporal = _analisis_temporal_vacio(inicio_mes, fin_mes)

    return {
        "anio": anio,
        "mes": mes,
        "nombre_mes": MESES[mes],
        "total_mes": float(total_mes),
        "numero_ventas": metricas["numero_tickets"],
        "numero_tickets": metricas["numero_tickets"],
        "ticket_promedio": metricas["ticket_promedio"],
        "unidades_vendidas": metricas["unidades_vendidas"],
        "productos_por_ticket": metricas["productos_por_ticket"],
        "promociones_utilizadas": metricas["promociones_utilizadas"],
        "venta_por_promociones": metricas["venta_por_promociones"],
        "desglose_dias": desglose_dias,
        "productos": _productos_vendidos(db, venta_ids),
        **temporal,
    }


# ============================
# REPORTE DE VENTAS POR AÑO
# ============================
@router.get("/ventas-anio", dependencies=_admin_reportes)
def ventas_por_anio(anio: int, db: Session = Depends(get_db)):
    ventas = (
        db.query(VentaModel)
        .filter(*filtro_anio_mx(VentaModel.fecha_hora, anio))
        .all()
    )

    total_anio = sum(float(v.total) for v in ventas)
    venta_ids = [v.id_venta for v in ventas]
    metricas = enriquecer_resumen_mes_anio(db, ventas, venta_ids)

    from collections import defaultdict

    meses_map = defaultdict(lambda: {"ventas": []})
    for v in ventas:
        m = fecha_mx_desde_utc_naive(v.fecha_hora).month
        meses_map[m]["ventas"].append(v)

    desglose_meses = []
    for m in sorted(meses_map.keys()):
        grupo = meses_map[m]["ventas"]
        sub = enriquecer_resumen_mes_anio(db, grupo, [x.id_venta for x in grupo])
        desglose_meses.append(
            {
                "mes": m,
                "nombre_mes": MESES[m],
                "total": sub["venta_total"],
                "venta_total": sub["venta_total"],
                "numero_ventas": sub["numero_tickets"],
                "numero_tickets": sub["numero_tickets"],
                "ticket_promedio": sub["ticket_promedio"],
                "unidades_vendidas": sub["unidades_vendidas"],
                "promociones_utilizadas": sub["promociones_utilizadas"],
                "venta_por_promociones": sub["venta_por_promociones"],
            }
        )

    return {
        "anio": anio,
        "total_anio": float(total_anio),
        "numero_ventas": metricas["numero_tickets"],
        "numero_tickets": metricas["numero_tickets"],
        "ticket_promedio": metricas["ticket_promedio"],
        "unidades_vendidas": metricas["unidades_vendidas"],
        "productos_por_ticket": metricas["productos_por_ticket"],
        "promociones_utilizadas": metricas["promociones_utilizadas"],
        "venta_por_promociones": metricas["venta_por_promociones"],
        "desglose_meses": desglose_meses,
        "productos": _productos_vendidos(db, venta_ids),
    }


# ============================
# RANKING DE PRODUCTOS VENDIDOS
# ============================
@router.get("/productos-ranking", dependencies=_admin_reportes)
def productos_ranking(
    periodo: str,
    fecha: date | None = None,
    anio: int | None = None,
    mes: int | None = None,
    orden: str = "cantidad",
    db: Session = Depends(get_db),
):
    if periodo not in ("dia", "mes", "anio"):
        raise HTTPException(status_code=400, detail="Periodo inválido. Use: dia, mes, anio")
    if orden not in ("cantidad", "subtotal"):
        raise HTTPException(status_code=400, detail="Orden inválido. Use: cantidad, subtotal")

    if periodo == "dia":
        if not fecha:
            raise HTTPException(status_code=400, detail="Indica la fecha")
        filtro = and_(*filtro_dia_mx(VentaModel.fecha_hora, fecha))
        periodo_label = str(fecha)
    elif periodo == "mes":
        if not anio or not mes:
            raise HTTPException(status_code=400, detail="Indica año y mes")
        if mes < 1 or mes > 12:
            raise HTTPException(status_code=400, detail="Mes inválido")
        filtro = and_(*filtro_mes_mx(VentaModel.fecha_hora, anio, mes))
        periodo_label = f"{MESES[mes]} {anio}"
    else:
        if not anio:
            raise HTTPException(status_code=400, detail="Indica el año")
        filtro = and_(*filtro_anio_mx(VentaModel.fecha_hora, anio))
        periodo_label = str(anio)

    ranking, total_cantidad, total_subtotal = _productos_ranking(db, filtro, orden)

    num_ventas = (
        db.query(func.count(VentaModel.id_venta))
        .filter(filtro)
        .scalar()
    )

    return {
        "periodo": periodo,
        "periodo_label": periodo_label,
        "fecha": str(fecha) if fecha else None,
        "anio": anio,
        "mes": mes,
        "nombre_mes": MESES[mes] if mes else None,
        "orden": orden,
        "numero_ventas": int(num_ventas or 0),
        "total_unidades": float(total_cantidad),
        "total_ingresos": float(total_subtotal),
        "productos": ranking,
    }


# ============================
# REPORTE DE CONSUMO DE INSUMOS
# ============================
@router.get("/consumo-insumos", dependencies=_admin_reportes)
def consumo_insumos(fecha: date, db: Session = Depends(get_db)):
    filas = (
        db.query(
            InsumoModel.id_insumo,
            InsumoModel.nombre,
            InsumoModel.unidad,
            InsumoModel.stock_bodega,
            InsumoModel.stock_cafeteria,
            InsumoModel.stock_actual,
            InsumoModel.stock_minimo,
            func.coalesce(
                func.sum(RecetaInsumoModel.cantidad * DetalleVentaModel.cantidad),
                0,
            ).label("cantidad_consumida"),
        )
        .select_from(DetalleVentaModel)
        .join(VentaModel, VentaModel.id_venta == DetalleVentaModel.id_venta)
        .join(
            RecetaModel,
            and_(
                RecetaModel.id_producto == DetalleVentaModel.id_producto,
                RecetaModel.activo == True,
            ),
        )
        .join(RecetaInsumoModel, RecetaInsumoModel.id_receta == RecetaModel.id_receta)
        .join(InsumoModel, InsumoModel.id_insumo == RecetaInsumoModel.id_insumo)
        .filter(*filtro_dia_mx(VentaModel.fecha_hora, fecha))
        .group_by(
            InsumoModel.id_insumo,
            InsumoModel.nombre,
            InsumoModel.unidad,
            InsumoModel.stock_bodega,
            InsumoModel.stock_cafeteria,
            InsumoModel.stock_actual,
            InsumoModel.stock_minimo,
        )
        .all()
    )

    consumo = [
        {
            "id_insumo": r.id_insumo,
            "nombre": r.nombre,
            "unidad": r.unidad,
            "cantidad_consumida": float(r.cantidad_consumida),
            "stock_bodega": float(r.stock_bodega or 0),
            "stock_cafeteria": float(r.stock_cafeteria or 0),
            "stock_actual": float(r.stock_actual or 0),
            "stock_minimo": float(r.stock_minimo),
            "alerta": float(r.stock_cafeteria or 0) <= float(r.stock_minimo or 0),
        }
        for r in filas
    ]

    return {
        "fecha": fecha,
        "consumo": consumo,
    }


# ============================
# TIEMPOS DE PREPARACIÓN (COMANDERA)
# ============================
@router.get("/tiempos-preparacion", dependencies=_admin_reportes)
def tiempos_preparacion_dia(fecha: date, db: Session = Depends(get_db)):
    lineas = (
        db.query(DetallePedidoModel, PedidoModel)
        .join(PedidoModel, PedidoModel.id_pedido == DetallePedidoModel.id_pedido)
        .filter(
            DetallePedidoModel.en_comanda == True,
            DetallePedidoModel.fecha_listo_comanda.isnot(None),
            DetallePedidoModel.fecha_envio_comanda.isnot(None),
            func.date(DetallePedidoModel.fecha_listo_comanda) == fecha,
        )
        .order_by(PedidoModel.numero_mesa, DetallePedidoModel.fecha_listo_comanda)
        .all()
    )

    if not lineas:
        return {
            "fecha": fecha,
            "promedio_general_segundos": 0,
            "promedio_general_texto": "0s",
            "por_mesa": [],
        }

    pedidos_map: dict[int, dict] = {}
    for detalle, pedido in lineas:
        pid = pedido.id_pedido
        if pid not in pedidos_map:
            pedidos_map[pid] = {
                "id_pedido": pid,
                "numero_mesa": pedido.numero_mesa,
                "lineas": [],
                "_inicios": [],
                "_fines": [],
            }

        seg = segundos_entre(detalle.fecha_envio_comanda, detalle.fecha_listo_comanda) or 0
        pedidos_map[pid]["lineas"].append({
            "nombre_producto": detalle.nombre_producto,
            "cantidad": float(detalle.cantidad),
            "inicio": detalle.fecha_envio_comanda.isoformat(),
            "fin": detalle.fecha_listo_comanda.isoformat(),
            "segundos": seg,
            "duracion_texto": formatear_duracion(seg),
        })
        pedidos_map[pid]["_inicios"].append(detalle.fecha_envio_comanda)
        pedidos_map[pid]["_fines"].append(detalle.fecha_listo_comanda)

    pedidos_list = []
    for ped in pedidos_map.values():
        inicio_ped = min(ped["_inicios"])
        fin_ped = max(ped["_fines"])
        seg_ped = segundos_entre(inicio_ped, fin_ped) or 0
        pedidos_list.append({
            "id_pedido": ped["id_pedido"],
            "numero_mesa": ped["numero_mesa"],
            "inicio": inicio_ped.isoformat(),
            "fin": fin_ped.isoformat(),
            "segundos_pedido": seg_ped,
            "duracion_pedido_texto": formatear_duracion(seg_ped),
            "num_lineas": len(ped["lineas"]),
            "lineas": ped["lineas"],
        })

    mesas_map: dict[int, list] = {}
    for ped in pedidos_list:
        mesas_map.setdefault(ped["numero_mesa"], []).append(ped)

    por_mesa = []
    todos_segundos = []
    for mesa in sorted(mesas_map.keys()):
        pedidos_mesa = mesas_map[mesa]
        segundos_mesa = [p["segundos_pedido"] for p in pedidos_mesa]
        promedio = sum(segundos_mesa) / len(segundos_mesa)
        todos_segundos.extend(segundos_mesa)
        por_mesa.append({
            "numero_mesa": mesa,
            "total_pedidos": len(pedidos_mesa),
            "promedio_segundos": round(promedio),
            "promedio_texto": formatear_duracion(round(promedio)),
            "max_segundos": max(segundos_mesa),
            "max_texto": formatear_duracion(max(segundos_mesa)),
            "pedidos": pedidos_mesa,
        })

    promedio_general = sum(todos_segundos) / len(todos_segundos)

    return {
        "fecha": fecha,
        "total_pedidos": len(pedidos_list),
        "promedio_general_segundos": round(promedio_general),
        "promedio_general_texto": formatear_duracion(round(promedio_general)),
        "por_mesa": por_mesa,
    }


@router.get("/resumen-dashboard", dependencies=[Depends(require_module("/dashboard"))])
def resumen_dashboard(
    fecha: Optional[date] = None,
    db: Session = Depends(get_db),
    current: UsuarioModel = Depends(get_current_user),
):
    hoy = fecha or today_mx()
    es_admin = normalizar_rol(current.rol) == ADMIN
    filtro_dia = _filtro_fecha_hora_mx(VentaModel.fecha_hora, hoy)
    filtros_hoy = list(filtro_dia)
    if not es_admin:
        filtros_hoy.append(VentaModel.id_usuario == current.id_usuario)

    total_hoy = (
        db.query(func.coalesce(func.sum(VentaModel.total), 0))
        .filter(*filtros_hoy)
        .scalar()
    )

    num_ventas_hoy = (
        db.query(func.count(VentaModel.id_venta))
        .filter(*filtros_hoy)
        .scalar()
    )

    total_general = (
        db.query(func.coalesce(func.sum(VentaModel.total), 0))
        .scalar()
    )

    ventas_query = (
        db.query(VentaModel, UsuarioModel, ClienteModel)
        .join(UsuarioModel, UsuarioModel.id_usuario == VentaModel.id_usuario)
        .outerjoin(ClienteModel, ClienteModel.id_cliente == VentaModel.id_cliente)
        .filter(*filtros_hoy)
        .order_by(VentaModel.fecha_hora.desc())
    )

    ventas_rows = ventas_query.all()
    venta_ids = [venta.id_venta for venta, _, _ in ventas_rows]
    pedidos_map = {
        p.id_venta: p
        for p in db.query(PedidoModel).filter(PedidoModel.id_venta.in_(venta_ids)).all()
    } if venta_ids else {}
    comanda_map = _comanda_map_por_pedidos(
        db, [p.id_pedido for p in pedidos_map.values()]
    )

    cuentas_hoy = []
    segundos_comanda = []
    for venta, usuario, cliente in ventas_rows:
        pedido = pedidos_map.get(venta.id_venta)
        if venta.para_llevar or not pedido:
            comanda = {
                "estado": "no_aplica",
                "segundos": None,
                "texto": "—",
                "inicio": None,
                "fin": None,
            }
        else:
            comanda = comanda_map.get(
                pedido.id_pedido,
                {
                    "estado": "no_aplica",
                    "segundos": None,
                    "texto": "—",
                    "inicio": None,
                    "fin": None,
                },
            )
            if comanda["estado"] == "completada" and comanda["segundos"] is not None:
                segundos_comanda.append(comanda["segundos"])

        cuentas_hoy.append({
            "id_venta": venta.id_venta,
            "fecha_hora": isoformat_utc(venta.fecha_hora),
            "mesa_label": _mesa_label_venta(venta),
            "para_llevar": bool(venta.para_llevar),
            "total": float(venta.total),
            "forma_pago": venta.forma_pago,
            "cajero_nombre": usuario.nombre,
            "cajero_login": usuario.usuario_login,
            "cliente_nombre": cliente.nombre if cliente else None,
            "comanda_estado": comanda["estado"],
            "comanda_inicio": comanda["inicio"],
            "comanda_fin": comanda["fin"],
            "comanda_segundos": comanda["segundos"],
            "comanda_texto": comanda["texto"],
        })

    comanda_promedio_segundos = (
        round(sum(segundos_comanda) / len(segundos_comanda))
        if segundos_comanda
        else 0
    )

    # Top 5 productos por ventas (histórico)
    top_productos = (
        db.query(
            DetalleVentaModel.id_producto,
            func.sum(DetalleVentaModel.cantidad).label("cantidad"),
            func.sum(DetalleVentaModel.subtotal).label("subtotal"),
        )
        .join(VentaModel, VentaModel.id_venta == DetalleVentaModel.id_venta)
        .group_by(DetalleVentaModel.id_producto)
        .order_by(func.sum(DetalleVentaModel.subtotal).desc())
        .limit(5)
        .all()
    )

    productos_data = []
    if top_productos:
        ids_top = [p.id_producto for p in top_productos]
        prods_map = {
            pr.id_producto: pr
            for pr in db.query(ProductoModel).filter(ProductoModel.id_producto.in_(ids_top)).all()
        }
        for p in top_productos:
            prod = prods_map.get(p.id_producto)
            if not prod:
                continue
            productos_data.append({
                "id_producto": prod.id_producto,
                "nombre": prod.nombre,
                "cantidad": float(p.cantidad),
                "subtotal": float(p.subtotal),
            })

    filtro_gastos = _filtro_fecha_hora_mx(GastoModel.fecha_hora, hoy)
    total_gastos_hoy = (
        db.query(func.coalesce(func.sum(GastoModel.monto), 0))
        .filter(*filtro_gastos)
        .scalar()
    )
    num_gastos_hoy = (
        db.query(func.count(GastoModel.id_gasto))
        .filter(*filtro_gastos)
        .scalar()
    )
    gastos_hoy_rows = (
        db.query(GastoModel, UsuarioModel)
        .join(UsuarioModel, UsuarioModel.id_usuario == GastoModel.id_usuario)
        .filter(*filtro_gastos)
        .order_by(GastoModel.fecha_hora.desc())
        .all()
    )
    gastos_hoy = [
        {
            "id_gasto": g.id_gasto,
            "descripcion": g.descripcion,
            "monto": float(g.monto),
            "fecha_hora": isoformat_utc(g.fecha_hora),
            "usuario_nombre": u.nombre,
        }
        for g, u in gastos_hoy_rows
    ]
    capital_neto_hoy = float(total_hoy) - float(total_gastos_hoy)

    return {
        "hoy": str(hoy),
        "total_hoy": float(total_hoy),
        "num_ventas_hoy": int(num_ventas_hoy),
        "total_general": float(total_general),
        "top_productos": productos_data,
        "cuentas_hoy": cuentas_hoy,
        "comanda_promedio_segundos": comanda_promedio_segundos,
        "comanda_promedio_texto": formatear_duracion(comanda_promedio_segundos),
        "comanda_completadas_hoy": len(segundos_comanda),
        "total_gastos_hoy": float(total_gastos_hoy),
        "num_gastos_hoy": int(num_gastos_hoy),
        "capital_neto_hoy": capital_neto_hoy,
        "gastos_hoy": gastos_hoy,
    }
