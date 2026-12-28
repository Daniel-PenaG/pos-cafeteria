/**
 * Misma fórmula que backend RecetaService.calcular_precio_venta (vista previa en UI).
 */
export function precioSugeridoDesdeCostoReceta(costoTotal, margenGanancia, gastosFijos) {
  const costo = Number(costoTotal) || 0;
  const margen = Number(margenGanancia) || 0;
  const gastos = Number(gastosFijos) || 0;
  const valor = (costo + gastos / 1000) * (1 + margen / 100);
  return Math.round(valor * 100) / 100;
}