# Requisitos para Bases de Datos e IA

| Información para Bases de Datos | Consulta o control requerido |
|---|---|
| Material, almacén, stock físico, reservas, suministro confirmado y política min/reorden/óptimo/máximo | Posición por material y almacén, faltante MRP y cantidad de reposición. |
| Proveedor, validación fiscal y vigencia, OC y partidas, centro de costos, saldo, compromisos, umbrales y firmas | Proveedor elegible, saldo disponible y trazabilidad de aprobación por OC. |
| Recepciones y facturas por partida de OC, unidades aceptadas y cantidad ya facturada | Discrepancias de cantidad, precio, importe, moneda o proveedor y detección de duplicados. |
| Producto, lote, BOM y versión, orden, reservas y registros de consumo | Requerimiento por OP y cobertura por material. |
| Línea, máquina, calendario, asignaciones, horas, tarifas y costos de OP | Disponibilidad por intervalo y comparación del costo real frente al estándar. |

Campos obligatorios y referencias a catálogos deben validarse con restricciones equivalentes a `NOT NULL` y `FK`. Usar cantidades enteras positivas para piezas, importes decimales de precisión definida y estados controlados. Registrar transiciones de OC desde pendiente de aprobación hasta emitida, recibida parcial o totalmente y pagada, y de OP desde planeada hasta liberada, en proceso y cerrada. Controlar rechazos y cancelaciones según el estado y liberar reservas al cancelar. Las reservas y actualizaciones de inventario se confirman de forma atómica, con revalidación de disponibilidad bajo concurrencia y rechazo de saldos negativos. Usar identificadores únicos de movimiento para evitar duplicados al reintentar.

| Decisión que apoya IA | Datos de entrada | Resultado y control humano |
|---|---|---|
| Recomendar reposición y nivel de firma | Posición, punto de reorden, óptimo, máximo, faltante, saldo y matriz de autorización | Propuesta y motivo o excepción. Compras y Finanzas conservan la aprobación. |
| Detectar discrepancias de pago | OC, recepción aceptada y factura por partida | Dictamen con diferencias por campo. El ERP bloquea por regla y Finanzas resuelve la excepción. |
| Recomendar reprogramación | Horario, duración, carga y recursos habilitados | Intervalo o recurso alterno con motivo. El planeador confirma y el ERP vuelve a validar al reservar. |

Las bases de datos y el ERP aplican las restricciones transaccionales. Las recomendaciones se registran con entradas, regla, decisión y fecha para auditoría. [Esquema MongoDB](../esquemas_bd/esquema_mongodb.js) · [Esquema Neo4j](../esquemas_bd/esquema_neo4j.cypher)

[Volver al índice](../entrega_final_182483.md)
