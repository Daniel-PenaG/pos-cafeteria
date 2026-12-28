import { useEffect, useState } from "react";
import {
  getInsumos,
  createInsumo,
  updateInsumo,
  deleteInsumo,
  traspasoInsumoBodegaACafeteria,
} from "../services/insumosService";
import PageHeader from "../components/PageHeader";
import {
  numberInputFromApi,
  parseNumberField,
} from "../utils/numberInput";

const UNIDADES_GRUPOS = [
  {
    label: "Peso",
    opciones: [
      { value: "g", label: "Gramos (g)" },
      { value: "gr", label: "Gramos (gr)" },
      { value: "kg", label: "Kilogramos (kg)" },
    ],
  },
  {
    label: "Volumen",
    opciones: [
      { value: "ml", label: "Mililitros (ml)" },
      { value: "L", label: "Litros (L)" },
      { value: "litro", label: "Litro" },
    ],
  },
  {
    label: "Cantidad",
    opciones: [
      { value: "pz", label: "Pieza (pz)" },
      { value: "pieza", label: "Pieza" },
      { value: "unidad", label: "Unidad" },
    ],
  },
  {
    label: "Medidas de cocina",
    opciones: [
      { value: "taza", label: "Taza" },
      { value: "cda", label: "Cucharada (cda)" },
      { value: "cdta", label: "Cucharadita (cdta)" },
      { value: "oz", label: "Onza (oz)" },
    ],
  },
];

const UNIDADES_CONOCIDAS = UNIDADES_GRUPOS.flatMap((g) =>
  g.opciones.map((o) => o.value)
);
const MARGEN_INSUMO = 0.1;

/** costo_unitario = (precio_total * 1.10) / cantidad */
function calcularCostoDesdeCompra(precioTotal, cantidad) {
  const total = Number(precioTotal);
  const cant = Number(cantidad);
  if (!total || total <= 0 || !cant || cant <= 0) return null;
  const totalConMargen = total * (1 + MARGEN_INSUMO);
  return totalConMargen / cant;
}

export default function Insumos() {
  const [insumos, setInsumos] = useState([]);
  const [loading, setLoading] = useState(false);
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState(null);

  const [nombre, setNombre] = useState("");
  const [unidad, setUnidad] = useState("g");
  const [unidadOtra, setUnidadOtra] = useState("");
  const [usarUnidadOtra, setUsarUnidadOtra] = useState(false);
  const [stockBodega, setStockBodega] = useState("");
  const [stockCafeteria, setStockCafeteria] = useState("");
  const [stockMinimo, setStockMinimo] = useState("");
  const [traspasoInsumo, setTraspasoInsumo] = useState(null);
  const [cantidadTraspaso, setCantidadTraspaso] = useState("");
  const [costoUnitario, setCostoUnitario] = useState("");
  const [precioTotal, setPrecioTotal] = useState("");
  const [cantidadCompra, setCantidadCompra] = useState("");
  const costoCalculado = calcularCostoDesdeCompra(precioTotal, cantidadCompra);
  const totalConMargen =
    precioTotal && Number(precioTotal) > 0
      ? Number(precioTotal) * (1 + MARGEN_INSUMO)
      : null;

  const resetForm = () => {
    setNombre("");
    setUnidad("g");
    setUnidadOtra("");
    setUsarUnidadOtra(false);
    setStockBodega("");
    setStockCafeteria("");
    setStockMinimo("");
    setCostoUnitario("");
    setPrecioTotal("");
    setCantidadCompra("");
    setEditing(null);
  };

  const openNewModal = () => {
    resetForm();
    setShowModal(true);
  };

  const openEditModal = (insumo) => {
    setEditing(insumo);
    setNombre(insumo.nombre);
    const u = insumo.unidad || "g";
    if (UNIDADES_CONOCIDAS.includes(u)) {
      setUnidad(u);
      setUsarUnidadOtra(false);
      setUnidadOtra("");
    } else {
      setUnidad("otra");
      setUsarUnidadOtra(true);
      setUnidadOtra(u);
    }
    setStockBodega(numberInputFromApi(insumo.stock_bodega));
    setStockCafeteria(numberInputFromApi(insumo.stock_cafeteria));
    setStockMinimo(numberInputFromApi(insumo.stock_minimo));
    setCostoUnitario(numberInputFromApi(insumo.costo_unitario));
    setShowModal(true);
  };

  const loadInsumos = async () => {
    try {
      setLoading(true);
      const data = await getInsumos();
      setInsumos(data);
    } catch (err) {
      console.error("Error al cargar insumos:", err);
      alert("Error al cargar insumos");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInsumos();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!nombre.trim()) {
      alert("El nombre es obligatorio");
      return;
    }

    const bodega = parseNumberField(stockBodega, 0);
    const cafeteria = parseNumberField(stockCafeteria, 0);
    const minimo = parseNumberField(stockMinimo, 0);

    let costo;
    if (precioTotal.trim() !== "" || cantidadCompra.trim() !== "") {
      if (!precioTotal || Number(precioTotal) <= 0) {
        alert("Ingresa el precio total pagado (mayor a 0)");
        return;
      }
      if (!cantidadCompra || Number(cantidadCompra) <= 0) {
        alert("Ingresa la cantidad comprada (mayor a 0)");
        return;
      }
      costo = calcularCostoDesdeCompra(precioTotal, cantidadCompra);
    } else {
      costo = parseFloat(costoUnitario);
      if (costoUnitario === "" || isNaN(costo) || costo < 0) {
        alert("Ingresa precio total y cantidad, o un costo unitario válido");
        return;
      }
    }

    if (bodega < 0 || cafeteria < 0) {
      alert("El stock en bodega y cafetería debe ser mayor o igual a 0");
      return;
    }
    if (minimo < 0) {
      alert("El stock mínimo debe ser un número mayor o igual a 0");
      return;
    }

    const unidadFinal = usarUnidadOtra || unidad === "otra"
      ? unidadOtra.trim()
      : unidad.trim();

    if (!unidadFinal) {
      alert("Selecciona o escribe una unidad");
      return;
    }

    const payload = {
      nombre: nombre.trim(),
      unidad: unidadFinal,
      stock_bodega: bodega,
      stock_cafeteria: cafeteria,
      stock_actual: bodega + cafeteria,
      stock_minimo: minimo,
      costo_unitario: costo,
    };

    try {
      if (editing) {
        await updateInsumo(editing.id_insumo, payload);
        alert(
          "Insumo actualizado. Los precios del catálogo no se modifican; se editan en Productos."
        );
      } else {
        await createInsumo(payload);
        alert("Insumo creado");
      }
      setShowModal(false);
      resetForm();
      await loadInsumos();
    } catch (err) {
      console.error("Error:", err);
      const detail = err.response?.data?.detail;
      alert(
        typeof detail === "string"
          ? detail
          : Array.isArray(detail)
            ? detail.map((d) => d.msg).join(", ")
            : "Error al guardar el insumo"
      );
    }
  };

  const handleDelete = async (insumo) => {
    if (!window.confirm(`¿Eliminar insumo "${insumo.nombre}"?`)) return;

    try {
      await deleteInsumo(insumo.id_insumo);
      alert("Insumo eliminado");
      await loadInsumos();
    } catch (err) {
      console.error("Error:", err);
      alert(
        err.response?.data?.detail ||
          "No se pudo eliminar. Puede estar en uso en una receta."
      );
    }
  };

  const stockBajo = (insumo) =>
    Number(insumo.stock_cafeteria ?? insumo.stock_actual) <= Number(insumo.stock_minimo);

  const handleTraspaso = async (e) => {
    e.preventDefault();
    if (!traspasoInsumo) return;
    const cant = parseFloat(cantidadTraspaso);
    if (!cantidadTraspaso || isNaN(cant) || cant <= 0) {
      alert("Indica una cantidad mayor a 0");
      return;
    }
    try {
      await traspasoInsumoBodegaACafeteria(traspasoInsumo.id_insumo, cant);
      setTraspasoInsumo(null);
      setCantidadTraspaso("");
      await loadInsumos();
      alert("Traspaso registrado (bodega → cafetería)");
    } catch (err) {
      alert(err.response?.data?.detail || "No se pudo traspasar");
    }
  };

  return (
    <div className="page">
      <PageHeader
        title="Insumos"
        subtitle="Bodega (compras) y cafetería (ventas). Traspasa antes de usar en mostrador."
      >
        <button type="button" className="btn btn--primary" onClick={openNewModal}>
          Nuevo insumo
        </button>
      </PageHeader>

      {loading ? (
        <div className="loading-state">Cargando…</div>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Nombre</th>
                <th>Unidad</th>
                <th>Bodega</th>
                <th>Cafetería</th>
                <th>Total</th>
                <th>Mín. cafetería</th>
                <th>Costo unitario</th>
                <th>Estado</th>
                <th>Acciones</th>
              </tr>
            </thead>
          <tbody>
            {insumos.length === 0 ? (
              <tr>
                <td colSpan="10" className="empty-state">
                  No hay insumos registrados
                </td>
              </tr>
            ) : (
              insumos.map((i) => (
                <tr key={i.id_insumo}>
                  <td>{i.id_insumo}</td>
                  <td>{i.nombre}</td>
                  <td>{i.unidad}</td>
                  <td>{Number(i.stock_bodega ?? 0)}</td>
                  <td>{Number(i.stock_cafeteria ?? i.stock_actual)}</td>
                  <td>{Number(i.stock_actual)}</td>
                  <td>{Number(i.stock_minimo)}</td>
                  <td>${Number(i.costo_unitario ?? 0).toFixed(4)}</td>
                  <td>
                    {stockBajo(i) ? (
                      <span className="badge" style={{ background: "#fde8e8", color: "var(--danger)" }}>
                        Stock bajo
                      </span>
                    ) : (
                      <span className="badge badge--ok">OK</span>
                    )}
                  </td>
                  <td>
                    <div className="btn-group">
                      <button
                        type="button"
                        className="btn btn--accent btn--sm"
                        onClick={() => {
                          setTraspasoInsumo(i);
                          setCantidadTraspaso("");
                        }}
                        title="Mover de bodega a cafetería"
                      >
                        Traspaso
                      </button>
                      <button
                        type="button"
                        className="btn btn--secondary btn--sm"
                        onClick={() => openEditModal(i)}
                      >
                        Editar
                      </button>
                      <button
                        type="button"
                        className="btn btn--danger btn--sm"
                        onClick={() => handleDelete(i)}
                      >
                        Eliminar
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
          </table>
        </div>
      )}

      {showModal && (
        <div className="modal-overlay">
          <div className="modal-box">
            <h2>{editing ? "Editar insumo" : "Nuevo insumo"}</h2>

            <form onSubmit={handleSubmit}>
              <div style={{ marginBottom: 16 }}>
                <label style={{ display: "block", marginBottom: 6 }}>
                  Nombre *
                </label>
                <input
                  type="text"
                  value={nombre}
                  onChange={(e) => setNombre(e.target.value)}
                  required
                  autoFocus
                />
              </div>

              <div style={{ marginBottom: 16 }}>
                <label style={{ display: "block", marginBottom: 6 }}>
                  Unidad *
                </label>
                <select
                  value={usarUnidadOtra || unidad === "otra" ? "otra" : unidad}
                  onChange={(e) => {
                    const val = e.target.value;
                    if (val === "otra") {
                      setUsarUnidadOtra(true);
                      setUnidad("otra");
                    } else {
                      setUsarUnidadOtra(false);
                      setUnidad(val);
                      setUnidadOtra("");
                    }
                  }}
                  required={!usarUnidadOtra}
                >
                  {UNIDADES_GRUPOS.map((grupo) => (
                    <optgroup key={grupo.label} label={grupo.label}>
                      {grupo.opciones.map((op) => (
                        <option key={op.value} value={op.value}>
                          {op.label}
                        </option>
                      ))}
                    </optgroup>
                  ))}
                  <option value="otra">Otra (escribir)</option>
                </select>
                {(usarUnidadOtra || unidad === "otra") && (
                  <input
                    type="text"
                    value={unidadOtra}
                    onChange={(e) => setUnidadOtra(e.target.value)}
                    placeholder="Ej. bolsa, caja, lb..."
                    required
                    style={{ marginTop: 8 }}
                  />
                )}
              </div>

              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "1fr 1fr 1fr",
                  gap: 12,
                }}
              >
                <div>
                  <label style={{ display: "block", marginBottom: 6 }}>
                    Stock bodega
                  </label>
                  <input
                    type="number"
                    min="0"
                    step="0.001"
                    value={stockBodega}
                    onChange={(e) => setStockBodega(e.target.value)}
                    placeholder="Reserva / compras"
                  />
                </div>
                <div>
                  <label style={{ display: "block", marginBottom: 6 }}>
                    Stock cafetería
                  </label>
                  <input
                    type="number"
                    min="0"
                    step="0.001"
                    value={stockCafeteria}
                    onChange={(e) => setStockCafeteria(e.target.value)}
                    placeholder="En mostrador"
                  />
                </div>
                <div>
                  <label style={{ display: "block", marginBottom: 6 }}>
                    Mín. en cafetería
                  </label>
                  <input
                    type="number"
                    min="0"
                    step="0.001"
                    value={stockMinimo}
                    onChange={(e) => setStockMinimo(e.target.value)}
                    placeholder="Alerta stock bajo"
                  />
                </div>
              </div>
              <p style={{ fontSize: 12, color: "#6b7280", margin: "8px 0 0" }}>
                Las <strong>compras</strong> suman en bodega. Las <strong>ventas</strong> restan
                de cafetería. Usa Traspaso en la lista para llevar producto a mostrador.
              </p>

              <div
                style={{
                  marginTop: 16,
                  marginBottom: 16,
                  padding: 12,
                  backgroundColor: "#f0f9ff",
                  borderRadius: 8,
                  border: "1px solid #bae6fd",
                }}
              >
                <label style={{ display: "block", marginBottom: 8, fontWeight: 600 }}>
                  Calcular costo unitario desde compra
                </label>
                <p style={{ margin: "0 0 12px", fontSize: 13, color: "#555" }}>
                  Precio total + 10% ÷ cantidad. Ej: $500 → $550 ÷ 1000 = $0.55 c/u
                </p>
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "1fr 1fr",
                    gap: 12,
                    marginBottom: 12,
                  }}
                >
                  <div>
                    <label style={{ display: "block", marginBottom: 6, fontSize: 13 }}>
                      Precio total pagado ($)
                    </label>
                    <input
                      type="number"
                      min="0"
                      step="0.01"
                      value={precioTotal}
                      onChange={(e) => setPrecioTotal(e.target.value)}
                      placeholder="Ej. 500"
                    />
                  </div>
                  <div>
                    <label style={{ display: "block", marginBottom: 6, fontSize: 13 }}>
                      Cantidad comprada
                    </label>
                    <input
                      type="number"
                      min="0"
                      step="0.001"
                      value={cantidadCompra}
                      onChange={(e) => setCantidadCompra(e.target.value)}
                      placeholder="Ej. 1000"
                    />
                  </div>
                </div>
                {totalConMargen != null && costoCalculado != null && (
                  <div style={{ fontSize: 13, color: "#374151", lineHeight: 1.6 }}>
                    <div>
                      Total + 10%: <strong>${totalConMargen.toFixed(2)}</strong>
                      <span style={{ color: "#888" }}>
                        {" "}
                        (${Number(precioTotal).toFixed(2)} × 1.10)
                      </span>
                    </div>
                    <div>
                      Costo unitario: <strong>${costoCalculado.toFixed(4)}</strong>
                      <span style={{ color: "#888" }}>
                        {" "}
                        (${totalConMargen.toFixed(2)} ÷ {cantidadCompra})
                      </span>
                    </div>
                  </div>
                )}
              </div>

              <div className="form-row">
                <label>Costo unitario (manual, si no usas el cálculo de arriba)</label>
                <input
                  type="number"
                  min="0"
                  step="0.0001"
                  value={costoUnitario}
                  onChange={(e) => setCostoUnitario(e.target.value)}
                  disabled={precioTotal !== "" || cantidadCompra !== ""}
                  placeholder="Ej. 0.55"
                />
              </div>

              <div className="modal-footer">
                <button
                  type="button"
                  onClick={() => {
                    setShowModal(false);
                    resetForm();
                  }}
                  className="btn btn--secondary"
                >
                  Cancelar
                </button>
                <button type="submit" className="btn btn--primary">
                  {editing ? "Actualizar" : "Guardar"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {traspasoInsumo && (
        <div className="modal-overlay">
          <div className="modal-box">
            <h2>Traspaso a cafetería</h2>
            <p style={{ marginBottom: 12 }}>
              <strong>{traspasoInsumo.nombre}</strong> — en bodega:{" "}
              {Number(traspasoInsumo.stock_bodega ?? 0)}
            </p>
            <form onSubmit={handleTraspaso}>
              <label style={{ display: "block", marginBottom: 8 }}>
                Cantidad a mover a mostrador
              </label>
              <input
                type="number"
                min="0.001"
                step="0.001"
                value={cantidadTraspaso}
                onChange={(e) => setCantidadTraspaso(e.target.value)}
                required
                autoFocus
              />
              <div className="modal-footer" style={{ marginTop: 16 }}>
                <button
                  type="button"
                  className="btn btn--secondary"
                  onClick={() => setTraspasoInsumo(null)}
                >
                  Cancelar
                </button>
                <button type="submit" className="btn btn--primary">
                  Confirmar traspaso
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
