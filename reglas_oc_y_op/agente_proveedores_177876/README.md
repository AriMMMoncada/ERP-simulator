# Agente de recomendación de proveedores alternativos — 177876

**Issue:** [#453](https://github.com/jesusrevilla/ERP-simulator/issues/453)
**Alumno:** Bruno Axel Puente Luna
**Módulo:** Reglas de Órdenes de Compra (OC) y Órdenes de Producción (OP)

## Propósito

Evaluar proveedores alternativos para un material requerido cuando el proveedor inicialmente considerado no es elegible. El agente aplica reglas deterministas de elegibilidad y un criterio de utilidad ordenado para recomendar una alternativa explicable.

## Alineación con el repositorio

- `Business-Partners/sql/supplier_rules.sql` aporta la relación proveedor-material, proveedor preferente, `lead_time_days`, `moq` y `order_multiple`.
- `Business-Partners/CristianGodinez/business_partner_events_cristian.py` proyecta el estado del Business Partner: tipo, activo y bloqueos por ámbito (`PURCHASES`).
- `Business-Partners/business-partners.md` identifica como integración pendiente vincular `supplier_code` con el `CardCode` antes de convertir una recomendación MRP en OC.
- `reglas_oc_y_op/eventos_isa95/actividad2_181591.json` documenta `RN-OC-02` (proveedor activo y con homologación vigente) y `RN-OC-01` (MOQ/MPQ).
- `datos/05_Contrato_de_Integracion_IA.md` define el caso `SUPPLIER_BLOCKED`, la explicación mediante `reasonCodes`, `correlationId`, caducidad y aprobación humana.

## Reglas de elegibilidad

1. `supplier_code` debe coincidir con el `CardCode` del proveedor enlazado.
2. El socio debe ser proveedor (`bp_type = V`) y estar activo.
3. No debe estar bloqueado para compras (`PURCHASES` o `ALL`).
4. La homologación debe estar explícitamente confirmada. Si no hay dato vigente, se excluye la alternativa (fail closed).
5. Debe existir una regla de suministro para el material solicitado.
6. Debe tener `lead_time_days`, `moq` y `order_multiple` válidos.
7. Si existe una fecha límite expresada como días disponibles, el Lead Time no debe excederla.
8. Si hay información explícita de capacidad y es insuficiente, el proveedor se excluye.

## Cálculo de cantidad

Se aplica RN-OC-01:

`cantidad_sugerida = ceil(max(requerimiento_neto, MOQ) / MPQ) * MPQ`

## Criterio de ranking

Se aplica orden lexicográfico, sin pesos arbitrarios:

1. Menor Lead Time.
2. Menor precio unitario, si está disponible.
3. Mayor desempeño, si está disponible.
4. Proveedor preferente como desempate.
5. Código para hacer el resultado determinista.

Los campos de precio, desempeño y capacidad son opcionales porque no están todos presentes en `supplier_rules.sql`. El agente no inventa valores faltantes y los deja visibles en la recomendación.

## Salida y seguridad

La salida incluye `recommendationId`, `scenario`, `correlationId`, `reasonCodes`, datos usados, alternativa recomendada, descartes, `requiresHumanApproval` y `expiresAt`. El agente no crea OC ni modifica proveedores, compras o inventario.

## Integración pendiente

El catálogo de Business Partners disponible contiene tipo, estado activo y bloqueos, pero no un atributo explícito de homologación. El agente exige ese dato de una fuente autorizada antes de recomendar. La integración productiva deberá proporcionar el estado de homologación vigente, además del mapeo `supplier_code` ↔ `CardCode`.

## Ejecutar pruebas

Desde la raíz del repositorio:

```bash
pytest -q tests/test_agente_recomendacion_177876.py
```
