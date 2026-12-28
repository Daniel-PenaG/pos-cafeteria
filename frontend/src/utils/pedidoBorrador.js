import { fingerprintLinea, fingerprintCombo } from "./operationIntent.js";
import { esLineaCancelada } from "./lineaPedidoAccion.js";
import { importeLinea } from "./promoCantidad.js";

export const PREFIJO_LINEA_BORRADOR = "borrador:";

export function isLineaBorrador(idDetalle) {
  return typeof idDetalle === "string" && idDetalle.startsWith(PREFIJO_LINEA_BORRADOR);
}

export function claveBorradorMesa({ modoParaLlevar, numeroMesa }) {
  const n = numeroMesa ?? 0;
  return `${modoParaLlevar ? "llevar" : "mesa"}:${n}`;
}

function nuevoIdBorrador() {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return `${PREFIJO_LINEA_BORRADOR}${crypto.randomUUID()}`;
  }
  return `${PREFIJO_LINEA_BORRADOR}${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

function subtotalDesdePayload(cantidad, precioUnitario, calculo) {
  if (calculo?.total_linea != null && Number.isFinite(Number(calculo.total_linea)) && cantidad === 1) {
    return Math.round(Number(calculo.total_linea) * 100) / 100;
  }
  return Math.round(Number(cantidad) * Number(precioUnitario) * 100) / 100;
}

/** Línea lista para el carrito (misma forma que API). */
export function lineaBorradorADisplay(entry) {
  const cantidad = Number(entry.cantidad) || 1;
  const precio = Number(entry.syncPayload?.precio_unitario ?? entry.precio_unitario ?? 0);
  const subtotal = subtotalDesdePayload(cantidad, precio, entry.calculo);
  return {
    id_detalle_pedido: entry.id,
    id_producto: entry.id_producto,
    nombre_producto: entry.nombre_producto,
    nombre_promocion: entry.nombre_promocion ?? null,
    cantidad,
    precio_unitario: precio,
    precio_original: Number(entry.syncPayload?.precio_original ?? precio),
    subtotal,
    extras: entry.syncPayload?.extras ?? entry.extras ?? [],
    comentario: entry.syncPayload?.comentario ?? entry.comentario ?? null,
    en_comanda: false,
    cantidad_pendiente: cantidad,
    estado_linea: "ACTIVA",
    es_borrador: true,
  };
}

export function lineasBorradorADisplay(entries) {
  return (entries ?? []).map(lineaBorradorADisplay);
}

export function mergeCarritoConBorrador(lineasServidor, entriesBorrador) {
  return [...(lineasServidor ?? []), ...lineasBorradorADisplay(entriesBorrador)];
}

/** Línea que aún no fue a comanda (borrador local o servidor sin enviar). */
export function lineaPendienteComanda(item) {
  if (!item || esLineaCancelada(item)) return false;
  if (item.es_borrador) return true;
  if (item.en_comanda === true || item.en_comanda === 1) return false;
  return Number(item.cantidad) > 0;
}

export function lineasPendientesComanda(carrito, entriesBorrador = []) {
  const fromCart = (carrito ?? []).filter(lineaPendienteComanda);
  if (fromCart.length) return fromCart;
  const display = lineasBorradorADisplay(entriesBorrador);
  return display.filter(lineaPendienteComanda);
}

function fingerprintEntrada(entry, meta) {
  if (entry.tipo === "combo") {
    return fingerprintCombo({
      numeroMesa: meta.numeroMesa,
      paraLlevar: meta.modoParaLlevar,
      ...entry.syncPayload,
    });
  }
  return fingerprintLinea({
    numeroMesa: meta.numeroMesa,
    paraLlevar: meta.modoParaLlevar,
    ...entry.syncPayload,
  });
}

export function agregarLineaAlBorrador(lista, entrada, meta) {
  const fp = fingerprintEntrada(entrada, meta);
  const prev = lista ?? [];
  const idx = prev.findIndex((e) => e.fingerprint === fp && e.tipo === entrada.tipo);
  if (idx >= 0 && entrada.tipo === "linea") {
    const actual = prev[idx];
    const cantidad = Number(actual.cantidad) + Number(entrada.cantidad || 1);
    const next = [...prev];
    next[idx] = {
      ...actual,
      cantidad,
      syncPayload: { ...actual.syncPayload, cantidad },
    };
    return next;
  }
  const id = nuevoIdBorrador();
  const cantidad = Number(entrada.cantidad || 1);
  return [
    ...prev,
    {
      ...entrada,
      id,
      cantidad,
      fingerprint: fp,
      syncPayload: { ...entrada.syncPayload, cantidad },
    },
  ];
}

export function actualizarCantidadBorrador(lista, idDetalle, cantidad) {
  return (lista ?? []).map((e) =>
    e.id === idDetalle
      ? {
          ...e,
          cantidad,
          syncPayload: { ...e.syncPayload, cantidad },
        }
      : e
  );
}

export function actualizarComentarioBorrador(lista, idDetalle, comentario) {
  return (lista ?? []).map((e) =>
    e.id === idDetalle
      ? {
          ...e,
          comentario,
          syncPayload: { ...e.syncPayload, comentario },
        }
      : e
  );
}

export function quitarLineaBorrador(lista, idDetalle) {
  return (lista ?? []).filter((e) => e.id !== idDetalle);
}

export function totalLineasBorrador(entries) {
  return lineasBorradorADisplay(entries).reduce((acc, l) => acc + importeLinea(l), 0);
}

export function entradaLineaBorrador({
  producto,
  calculo,
  extras = [],
  cantidad = 1,
  comentario = null,
}) {
  const payload = {
    id_producto: producto.id_producto,
    cantidad,
    precio_unitario: Number(calculo.precio_unitario),
    precio_original: Number(calculo.precio_original_unitario),
    id_promocion: calculo.forzar_normal ? null : calculo.id_promocion,
    sin_promocion: Boolean(calculo.forzar_normal),
    extras,
    enviar_comanda: false,
    comentario: comentario?.trim() || null,
  };
  return {
    tipo: "linea",
    id_producto: producto.id_producto,
    nombre_producto: producto.nombre,
    nombre_promocion: calculo.nombre_promocion ?? null,
    cantidad,
    calculo,
    syncPayload: payload,
  };
}

export function entradaComboBorrador({ producto, combo, cantidad = 1 }) {
  const payload = {
    id_promocion: combo.id_promocion,
    cantidad,
    enviar_comanda: false,
  };
  return {
    tipo: "combo",
    id_producto: producto?.id_producto ?? null,
    nombre_producto: combo.nombre ?? producto?.nombre ?? "Combo",
    nombre_promocion: combo.nombre ?? null,
    cantidad,
    syncPayload: payload,
  };
}