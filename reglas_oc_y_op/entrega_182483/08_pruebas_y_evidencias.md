# Pruebas y evidencias

Escenarios de aceptación propuestos para el ERP. Los resultados de esta tabla son esperados. La evidencia de diseño está en el [modelo MRP](03_modelo_mrp.md), los [tres flujos de control](04_flujos_de_control.md), los [casos de uso](05_casos_de_uso.md) y el [catálogo de reglas ISA-95](../eventos_isa95/eventos_182483.json).

| ID y nivel | Entrada o acción | Resultado esperado |
|---|---|---|
| U-01 · Unidad | Posición 29, 30 y 31, con punto de reorden 30 y mínimo 20 | Evaluar compra en 29 y 30. En 31 no generar compra automática. |
| U-02 · Unidad | Posición 25, reorden 30, óptimo 50, máximo 60, faltante neto 30 | Proponer 30 unidades. Si el faltante neto sube a 36, derivar la excepción porque supera el máximo. |
| U-03 · Unidad | Demanda 11, lote 5, BOM de 2 RAM por unidad, 29 RAM disponibles | Planear 15 unidades y requerir 30 RAM. La OP queda bloqueada por 1 RAM faltante. |
| U-04 · Unidad | OC por 1 001 MXN y saldo presupuestal de 1 000 MXN | Bloquear emisión por presupuesto insuficiente. |
| U-05 · Unidad | OC 10 piezas a 20 MXN, recepción aceptada de 6 y factura por 6 a 20 MXN, sin impuestos en el ejemplo | Conciliar 120 MXN si las demás claves coinciden. Una factura de 7 piezas o de 6 a 21 MXN queda bloqueada. |
| U-06 · Unidad | Máquina con 3 horas disponibles en el intervalo y operación de 4 horas | No reservar el intervalo y solicitar alternativa. |
| U-07 · Unidad | Cantidad nula, estado fuera del catálogo, referencia inexistente o retiro que dejaría stock negativo | Rechazar cada operación con un motivo rastreable. |
| F-01 · Funcional | Posición 25, reorden 30, óptimo 50 y máximo 60. Proveedor activo y fiscalmente vigente. Saldo suficiente y firma válida | Generar propuesta de 25 sin faltantes adicionales, emitir OC, registrar recepción aceptada y actualizar inventario. Si se quita la firma o se inactiva al proveedor, bloquear la emisión. |
| F-02 · Funcional | Factura válida para una recepción de 6 piezas, seguida de un segundo envío con el mismo proveedor y folio | Autorizar solo la primera. Bloquear el duplicado y registrar el motivo. |
| F-03 · Funcional | Demanda 11, lote 5, 30 RAM utilizables y capacidad suficiente. Materiales 600 MXN, mano de obra 2 h × 100 MXN y máquina 3 h × 100 MXN | Liberar OP de 15 con reservas, registrar consumo y entrada, cerrar con costo real de 1 100 MXN. Si el estándar es 1 080 MXN, registrar desviación absoluta de aproximadamente 1.85 %. |
| F-04 · Funcional | Repetir la OP con 29 RAM disponibles o con máquina saturada | Sin material, bloquear y evaluar reposición. Con saturación, mantener la OP pendiente hasta aprobar y reservar una alternativa. |
| F-05 · Funcional | Dos OP intentan reservar simultáneamente 30 RAM cada una con 30 RAM disponibles | Confirmar una sola reserva. Devolver un faltante para la otra y conservar el saldo disponible en cero. |

[Volver al índice](../entrega_final_182483.md)
