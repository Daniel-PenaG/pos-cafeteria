import { puedeAgregarRapido } from "./agregadoRapido.js";

/**
 * Aplica la respuesta de /contexto (o caché) al flujo de ventas.
 * @returns {"agregado"|"combo"|"promo"|"modal"}
 */
export function resolverAccionDesdeContexto(ctx) {
  const paquetes = ctx?.paquetes ?? [];
  const promos = ctx?.promociones ?? [];
  const extras = ctx?.extras ?? [];
  if (paquetes.length > 0) return "combo";
  if (promos.length > 0) return "promo";
  if (
    puedeAgregarRapido({
      ...ctx,
      extras,
      promociones: promos,
      paquetes,
    })
  ) {
    return "agregado";
  }
  return "modal";
}

export function rellenarModalDesdeContexto(ctx) {
  return {
    extrasModal: ctx?.extras ?? [],
    promosDisponibles: ctx?.promociones ?? [],
    calculoInicialModal: ctx?.calculo_inicial ?? null,
    calculoPromo: ctx?.calculo_inicial ?? null,
  };
}