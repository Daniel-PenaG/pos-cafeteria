"""Liberar pedido ABIERTO sin productos activos (mesa en $0 / todo cancelado)."""

from app.models.models import PedidoModel
from tests.test_cancelacion_lineas import _ensure_mesa
from tests.test_seguridad_fase2a import _agregar_linea, _precio_producto

MESA_LIB = 77


def test_liberar_pedido_tras_cancelar_todo(client, auth_headers):
    _ensure_mesa(client, auth_headers, MESA_LIB)
    precio = _precio_producto(client, auth_headers)
    add = _agregar_linea(client, auth_headers, MESA_LIB, precio)
    assert add.status_code == 200, add.text
    pedido_id = add.json()["id_pedido"]
    lid = add.json()["lineas"][0]["id_detalle_pedido"]
    client.post(f"/pedidos/{pedido_id}/confirmar-comanda", headers=auth_headers)
    client.post(
        f"/pedidos/lineas/{lid}/cancelar",
        headers=auth_headers,
        json={"cantidad": 1, "motivo": "Producto no disponible", "cantidad_actual": 1},
    )
    res = client.post(
        f"/pedidos/{pedido_id}/liberar",
        headers=auth_headers,
        json={"motivo": "Todo cancelado"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body.get("sin_pedido") is True
    assert body.get("numero_mesa") == MESA_LIB

    from app.database import get_db
    from app.main import app

    db_gen = app.dependency_overrides[get_db]()
    db = next(db_gen)
    try:
        p = db.get(PedidoModel, pedido_id)
        assert p.estado == "CANCELADO"
    finally:
        try:
            next(db_gen)
        except StopIteration:
            pass

    mesa = client.get(
        f"/pedidos/mesa/{MESA_LIB}",
        headers=auth_headers,
        params={"id_usuario": 1, "para_llevar": False},
    )
    assert mesa.status_code == 200
    assert mesa.json().get("sin_pedido") is True


def test_liberar_rechaza_si_hay_productos_activos(client, auth_headers):
    _ensure_mesa(client, auth_headers, MESA_LIB + 1)
    precio = _precio_producto(client, auth_headers)
    add = _agregar_linea(client, auth_headers, MESA_LIB + 1, precio)
    pedido_id = add.json()["id_pedido"]
    res = client.post(f"/pedidos/{pedido_id}/liberar", headers=auth_headers, json={})
    assert res.status_code == 422
    assert "productos" in res.json().get("detail", "").lower()

