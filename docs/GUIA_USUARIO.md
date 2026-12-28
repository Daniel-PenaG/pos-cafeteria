# Guía rápida POS Coffee Song

Para cajeros, cocina y administración.  
Web: [pos-cafeteria-brown.vercel.app](https://pos-cafeteria-brown.vercel.app)

---

## 1. Entrar al sistema

1. Abre la web del POS.
2. Usuario y contraseña (te los da el administrador).
3. Según tu rol verás distintos menús:
   - **Cajero**: ventas, clientes, comanda, caja, etc.
   - **Cocina**: solo **Comandera**.
   - **Administrador**: todo.

Si cierras el navegador, la sesión suele quedar guardada; si pide login otra vez, vuelve a entrar.

---

## 2. Inventario (lo más importante)

En este POS el inventario son los **insumos** (café, leche, vasos, harina…).  
No se manejan “piezas de latte” en stock: se descuenta lo que dice la **receta** de cada producto.

Hay **dos ubicaciones** por insumo:

| Ubicación | Uso |
|-----------|-----|
| **Bodega** | Donde entra la mercancía (compras al proveedor). |
| **Cafetería** | Lo que hay en mostrador/cocina; **las ventas restan de aquí**. |

El **total** = bodega + cafetería.

### ¿Qué sube el stock?

| Acción | Dónde | Qué pasa |
|--------|--------|----------|
| **Registrar una compra** | **Compras** | Sube stock en **bodega** y guarda costo. |
| **Traspaso** | **Insumos** → **Traspaso** | Mueve cantidad de **bodega → cafetería** (antes del turno). |
| **Editar a mano** | **Insumos** → Editar | Ajustas bodega y/o cafetería (conteo físico). |

### ¿Qué baja el stock?

| Acción | Cuándo |
|--------|--------|
| **Cobrar una venta** (mesa o para llevar) | Descuenta de **cafetería** la **receta** + **extras**. Si solo hay en bodega, verás aviso: haz **Traspaso** primero. |

Si no alcanza stock, la venta **puede completarse igual** pero verás **advertencias**: conviene reabastecer pronto.

### Pasos para actualizar inventario (día a día)

**Opción A — Llegó mercancía del proveedor (lo normal)**

1. Menú **Compras**.
2. Escribe el **proveedor**.
3. Agrega cada **insumo**, **cantidad** comprada y **costo unitario** (precio por unidad que pagaste).
4. **Registrar compra**.  
   → Sube stock en **bodega**.
5. En **Insumos** → **Traspaso**: lleva lo necesario a **cafetería** para el día.

**Opción B — Conteo en anaquel / cierre de semana**

1. Menú **Insumos**.
2. Busca el insumo → **Editar**.
3. Ajusta **Stock actual** al número real.
4. Revisa **Stock mínimo**: si el actual cae por debajo, en **Reportes** verás alerta de bajo stock.

**Opción C — Producto nuevo en la cocina**

1. **Insumos** → crear el insumo (unidad: g, ml, pieza…).
2. **Recetas** → ligar insumos al **producto** de venta.
3. Primera entrada de mercancía: **Compras** o stock inicial en **Insumos**.

### Ver si falta algo

1. Menú **Reportes**.
2. Revisa la sección de **consumo / insumos** (stock actual vs mínimo).

---

## 3. Módulos por pantalla

### Inicio

**Dashboard** (admin)

- Ventas del día, gastos y capital neto.
- Puedes ajustar **margen de ganancia** y **gastos fijos** (afectan el **precio sugerido** por receta, **no** cambian solos los precios del menú).

---

### Catálogo (admin)

**Categorías**

- Agrupan productos (Bebidas, Postres…). Crear / editar / desactivar.

**Productos**

- Nombre, categoría y **precio de venta** (el del menú y lo que cobra el POS).
- **Precios del menú**: solo admin; alinea muchos precios con el menú impreso (confirmar antes).
- El **precio sugerido** por receta se ve al editar; **no se aplica solo**.

**Insumos**

- Materia prima: nombre, unidad, stock, mínimo, costo.
- Al cambiar costo, el sistema actualiza costos de **recetas**, no el precio del menú.

**Recetas**

- Qué insumos y cantidades lleva cada producto.
- Muestra **costo de preparación**, **precio en catálogo** y **precio sugerido** (solo referencia).

---

### Operación

**Ventas**

1. Elige **mesa** (1–20).
2. Toca productos; personaliza extras o comentarios si hace falta.
3. **Confirmar pedido** → va a cocina (comandera).
4. Cuando el cliente paga: **Cobrar** (efectivo con cambio, tarjeta, transferencia, mixto, puntos si aplica).

**Mesas activas**

- Vista rápida de mesas con pedido abierto.

**Para llevar**

- Misma idea que ventas; usa la mesa virtual **99**. Puede ir directo a cobro sin comanda según el flujo del local.

**Comandera** (cocina / barra)

- Lista lo enviado a cocina.
- Marca líneas **listas** cuando terminan.
- Cocina normalmente **no** cobra ni edita precios.

**Clientes**

- Alta por teléfono; código de fidelidad.
- Al cobrar puedes asignar cliente para **puntos**.

**Promociones**

- Descuentos 2×1, %, precio fijo (admin). Se aplican al agregar producto en ventas.

**Extras de venta**

- Modificadores (ej. leche de almendra) ligados a insumos; al venderse descuentan ese insumo.

**Productos para llevar**

- Qué ítems del catálogo salen en el módulo para llevar.

**Compras**

- Entrada de inventario con proveedor (ver sección 2).

**Gastos**

- Egresos del día (compras menores, gasolina…). Afectan capital neto en el dashboard.

**Cierre de caja**

1. **Abrir caja** al iniciar turno (fondo).
2. Durante el día: movimientos si aplica (retiro, gasto de caja).
3. **Arqueo / cerrar**: cuenta efectivo vs lo esperado.

**Tesorería** (si está activa — admin)

- Saldo por ubicación: cafetería, casa, banco.
- Traspasos, retiros, conciliación. No sustituye el cierre de caja del cajón.

---

### Administración (admin)

**Reportes**

- Ventas, productos más vendidos, **consumo de insumos**, alertas de stock.

**Cuentas por cajero**

- Revisión de cobros por usuario.

**Cierres del día**

- Historial de cierres operativos.

**Usuarios**

- Altas, roles (Admin / Cajero / Cocina) y qué módulos puede ver cada cajero.

**Auditoría**

- Registro de acciones sensibles en el sistema.

---

## 4. Resumen mental

```
Menú / precios     → Productos (tú decides el $)
Receta / costo     → Insumos + Recetas
Subir stock        → Compras (o ajuste en Insumos)
Bajar stock        → Cobrar ventas (automático)
¿Falta algo?       → Reportes
```

---

## 5. Dudas frecuentes

**¿Cambié la receta y cambió el precio en ventas?**  
No debería. El precio de venta solo cambia si lo editas en **Productos** (o usas “Precios del menú” / copiar sugerencia a propósito).

**¿Compré en el súper y no pasé por Compras?**  
El stock no sube solo. Registra **Compras** o ajusta **Stock actual** en **Insumos**.

**¿El cajero no ve Compras o Reportes?**  
El admin debe dar permisos en **Usuarios** → módulos del usuario.

---

*Coffee Song — POS Cafetería. Para soporte técnico o deploy, ver README y DOCUMENTACION en el repositorio.*