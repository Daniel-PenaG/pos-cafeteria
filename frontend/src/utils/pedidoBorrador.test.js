import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  PREFIJO_LINEA_BORRADOR,
  agregarLineaAlBorrador,
  claveBorradorMesa,
  entradaLineaBorrador,
  isLineaBorrador,
  mergeCarritoConBorrador,
  lineasPendientesComanda,
  quitarLineaBorrador,
} from "./pedidoBorrador.js";

const meta = { numeroMesa: 1, modoParaLlevar: false };

describe("pedidoBorrador", () => {
  it("isLineaBorrador detecta ids locales", () => {
    assert.equal(isLineaBorrador(`${PREFIJO_LINEA_BORRADOR}abc`), true);
    assert.equal(isLineaBorrador(12), false);
  });

  it("agrega y fusiona misma linea por fingerprint", () => {
    const producto = { id_producto: 1, nombre: "Agua" };
    const calculo = {
      precio_unitario: 20,
      precio_original_unitario: 20,
      margen_ok: true,
    };
    const a = entradaLineaBorrador({ producto, calculo, cantidad: 1 });
    const b = entradaLineaBorrador({ producto, calculo, cantidad: 1 });
    let list = agregarLineaAlBorrador([], a, meta);
    list = agregarLineaAlBorrador(list, b, meta);
    assert.equal(list.length, 1);
    assert.equal(list[0].cantidad, 2);
    assert.equal(list[0].syncPayload.cantidad, 2);
  });

  it("mergeCarritoConBorrador concatena servidor y borrador", () => {
    const producto = { id_producto: 2, nombre: "Cafe" };
    const calculo = { precio_unitario: 38, precio_original_unitario: 38 };
    const entry = agregarLineaAlBorrador([], entradaLineaBorrador({ producto, calculo }), meta)[0];
    const merged = mergeCarritoConBorrador(
      [{ id_detalle_pedido: 99, nombre_producto: "X", cantidad: 1, precio_unitario: 10, subtotal: 10, en_comanda: true }],
      [entry]
    );
    assert.equal(merged.length, 2);
    assert.equal(merged[1].es_borrador, true);
    assert.ok(isLineaBorrador(merged[1].id_detalle_pedido));
  });

  it("quitarLineaBorrador elimina por id", () => {
    const producto = { id_producto: 1, nombre: "A" };
    const calculo = { precio_unitario: 1, precio_original_unitario: 1 };
    const list = agregarLineaAlBorrador([], entradaLineaBorrador({ producto, calculo }), meta);
    const next = quitarLineaBorrador(list, list[0].id);
    assert.equal(next.length, 0);
  });

  it("lineasPendientesComanda incluye solo borrador", () => {
    const producto = { id_producto: 1, nombre: "Agua" };
    const calculo = { precio_unitario: 20, precio_original_unitario: 20 };
    const entries = agregarLineaAlBorrador([], entradaLineaBorrador({ producto, calculo }), meta);
    const pend = lineasPendientesComanda([], entries);
    assert.equal(pend.length, 1);
    assert.equal(pend[0].es_borrador, true);
  });

  it("claveBorradorMesa distingue mesa y para llevar", () => {
    assert.equal(claveBorradorMesa({ modoParaLlevar: false, numeroMesa: 3 }), "mesa:3");
    assert.equal(claveBorradorMesa({ modoParaLlevar: true, numeroMesa: 0 }), "llevar:0");
  });
});