# Entrega final — Reglas de órdenes de compra y producción

**Yazmin Guerrero Guevara · 182483 · Proyecto Integrador ERP Inteligente**

[Plan de trabajo #231](https://github.com/jesusrevilla/ERP-simulator/issues/231) · [Catálogo ISA-95](eventos_isa95/eventos_182483.json) · [Integridad de órdenes](../Integridad_de_las_transacciones/documentacion/04_integridad_ordenes.md)

## Alcance y resultado esperado

TechAssembly necesita atender la demanda sin liberar producción con faltantes o saturar máquinas, y necesita evitar compras fuera de presupuesto y pagos con discrepancias. En el flujo actual, Ventas registra la demanda, Almacén revisa existencias, Compras emite la orden, Finanzas coteja documentos manualmente y Producción asigna recursos y estima costos. Esta propuesta define las decisiones verificables desde la demanda o el punto de reorden hasta el pago de la OC o el cierre de la OP.

## Requerimientos y reglas

| Regla | Condición y resultado |
|---|---|
| OC_REG_01 · Origen | Registrar la requisición autorizada o la señal MRP como origen. El reabastecimiento automático se propone si la posición de inventario es menor o igual al punto de reorden. La requisición manual requiere autorización explícita y pasa por los mismos controles de proveedor, presupuesto y máximo. |
| OC_REG_02 · Proveedor | Antes de emitir, validar proveedor registrado y activo, con situación fiscal vigente. Si falla, devolver a Compras para corrección. |
| OC_REG_03 · Presupuesto | Verificar saldo por centro de costos. Si es suficiente, reservar presupuesto al aprobar y enrutar al nivel de firma digital configurado según el monto. Revalidar saldo de forma atómica antes de emitir. Una modificación de monto o proveedor devuelve la orden a aprobación. |
| OC_REG_04 · Pago | Liberar el pago solo cuando la factura coincida con la OC autorizada y la recepción aceptada. Cualquier incoherencia o documento faltante bloquea el pago y genera una alerta para Finanzas. |
| OP_REG_01 · Lote y materiales | Redondear demanda hacia arriba al múltiplo de lote y calcular la BOM vigente sobre la cantidad ajustada. Si falta material, bloquear liberación y evaluar requisición de compra según política de reorden. |
| OP_REG_02 · Capacidad | Validar capacidad por línea, máquina y horario, por ejemplo Línea de Ensamble A / Corte CNC 01. Liberar solo con materiales y capacidad reservados. Si la máquina está saturada, proponer horario o recurso alterno habilitado para aprobación del planeador. |
| OP_REG_03 · Consumo | Registrar insumos consumidos una sola vez por movimiento, mediante salida manual o backflush. Registrar horas efectivas de máquina y mano de obra con su tarifa aplicable. |
| OP_REG_04 · Cierre | Confirmar entrada de producto terminado, conciliar consumos y horas, liberar el sobrante de reservas y congelar el costo real y el estado de la OP al cerrar. |

### Parámetros operativos propuestos

- Por material y almacén, configurar `0 ≤ mínimo ≤ punto de reorden ≤ óptimo ≤ máximo`. El mínimo señala riesgo de desabasto y el punto de reorden dispara reposición. La posición para reposición es físico utilizable menos reservado más recepciones confirmadas en tránsito. Para liberar una OP solo cuentan existencias utilizables disponibles en piso o almacén, sin tránsito.
- Bajo el punto de reorden o justo en él, la propuesta en unidades es el mayor valor entre cero, la diferencia entre óptimo y posición, y el faltante neto del MRP. El faltante neto descuenta el suministro confirmado elegible. Si la cantidad propuesta excede el espacio hasta el máximo, registrar la excepción para Planeación sin emitir una OC automática. Si la cantidad calculada es cero, no se crea propuesta. Sobre el umbral, un faltante de BOM bloquea la OP y se envía a revisión.
- Cantidad OP = redondeo hacia arriba de demanda / lote × lote. Por ejemplo, 11 unidades con lote de 5 producen una OP de 15. Con 2 RAM por unidad, se validan 30 RAM antes de reservar.
- Conciliar por proveedor, moneda, folio y partida de OC, material, unidad de medida, cantidad recibida aceptada y pendiente de facturar, precio unitario e importes aplicables. Una recepción parcial permite facturar solo la cantidad aceptada y aún no facturada. Validar duplicados por proveedor y folio de factura.
- Costo real = suma de materiales consumidos valorizados, horas efectivas de mano de obra × tarifa y horas efectivas de máquina × tarifa. Registrar costo estándar para la cantidad terminada con la misma base de comparación. Después del cierre, cualquier ajuste se tramita con un movimiento autorizado y trazable.

## BPMN funcional por carriles

Los diagramas Mermaid representan eventos, actividades y compuertas del proceso propuesto.

```mermaid
flowchart TD
  subgraph V["Ventas"]
    A(["Pedido registrado"])
  end
  subgraph M["Motor MRP"]
    B["Redondear al lote y calcular BOM"]
    C{"¿Material disponible para la OP?"}
    D["Bloquear OP por faltante"]
    E{"¿Posición igual o inferior al punto de reorden?"}
    F["Calcular reposición y validar máximo"]
    G(["Excepción para Planeación"])
    H{"¿Cantidad positiva y dentro del máximo?"}
    Z(["Sin propuesta de compra"])
    Y{"¿Hay demanda de producción pendiente?"}
    W(["Reabastecimiento completado"])
  end
  subgraph P["Producción"]
    I["Evaluar capacidad y reservar recursos"]
  end
  subgraph AL["Almacén"]
    J(["Disminución de stock"])
    K["Confirmar recepción y actualizar existencias"]
  end
  subgraph CO["Compras"]
    L["Gestionar requisición y aprobación"]
    N{"¿OC emitida?"}
    O(["Compra devuelta o rechazada"])
  end
  A --> B --> C
  C -->|Sí| I
  C -->|No| D --> E
  J --> E
  E -->|No| Z
  E -->|Sí| F --> H
  H -->|Excede máximo| G
  H -->|Cantidad cero| Z
  H -->|Sí| L --> N
  N -->|Sí| K --> Y
  Y -->|Sí| C
  Y -->|No| W
  N -->|No| O
```

## Flujos de control

### Aprobación de compra

```mermaid
flowchart TD
  A(["Solicitud de OC"]) --> B{"¿Origen autorizado y proveedor válido?"}
  B -->|No| X(["Devolver a Compras con motivo"])
  B -->|Sí| C{"¿Presupuesto suficiente?"}
  C -->|No| X
  C -->|Sí| D["Determinar firmante por monto"]
  D --> E{"¿Firma autorizada?"}
  E -->|No| X
  E -->|Sí| F{"¿Reserva presupuestal confirmada?"}
  F -->|No| X
  F -->|Sí| G(["Emitir OC y registrar autorización"])
```

### Conciliación de tres vías

```mermaid
flowchart TD
  A(["Factura recibida"]) --> B["Recuperar OC autorizada y recepción aceptada"]
  B --> C{"¿Documentos completos, líneas coincidentes y factura única?"}
  C -->|Sí| D(["Autorizar pago y guardar evidencia"])
  C -->|No| E["Bloquear pago y alertar a Finanzas"]
  E --> F{"¿Discrepancia corregida?"}
  F -->|Sí| B
  F -->|No| G(["Mantener pago bloqueado"])
```

### Liberación, ejecución y cierre de producción

```mermaid
flowchart TD
  A(["Demanda de producción"]) --> B["Ajustar lote y calcular BOM"]
  B --> C{"¿Material y capacidad disponibles?"}
  C -->|Falta material| D(["Bloquear y evaluar reposición"])
  C -->|Falta capacidad| E["Proponer recurso alterno u horario"]
  E --> F{"¿Planeador aprueba?"}
  F -->|Sí| C
  F -->|No| G(["Mantener OP pendiente"])
  C -->|Sí| H["Reservar insumos y capacidad, liberar OP"]
  H --> I["Registrar consumos, horas y producción"]
  I --> J{"¿Registros completos y conciliados?"}
  J -->|No| K["Resolver incidencias"] --> J
  J -->|Sí| L(["Confirmar entrada y cerrar costo real"])
```

## Casos de uso

| Caso y responsable | Precondiciones y flujo normal | Excepción | Resultado |
|---|---|---|---|
| CU-01 · Proponer compra · Almacén/MRP | Material con política vigente. Leer existencias, reservas y tránsito, calcular posición y cantidad. | Si excede máximo, registrar excepción para Planeación. Si quedó sobre el punto de reorden, no emitir propuesta automática. | Propuesta trazable al material y la señal. |
| CU-02 · Emitir OC · Compras/Finanzas | Requisición con origen válido. Verificar proveedor, monto, centro de costos y autorización. | Datos inválidos, firma rechazada o saldo insuficiente devuelven la solicitud con motivo. | OC emitida con firma y presupuesto comprometido. |
| CU-03 · Recibir material · Almacén | OC emitida. Identificar partida y registrar unidades aceptadas. | Diferencias o rechazos se documentan y solo lo aceptado incrementa stock disponible. | Recepción trazable y estado actualizado en la misma transacción. |
| CU-04 · Autorizar pago · Finanzas | Factura identificada. Comparar con OC y recepciones aceptadas. | Cantidad superior a lo recibido, importe distinto o factura duplicada bloquean el pago. | Decisión registrada y evidencia de conciliación disponible. |
| CU-05 · Liberar OP · Producción | Demanda y versión BOM vigentes. Ajustar el lote, validar y reservar cantidad y capacidad. | Faltante bloquea y evalúa reabastecimiento. Saturación requiere reprogramación o recurso alterno. | OP liberada con insumos y horario reservados. |
| CU-06 · Cerrar OP · Producción/Finanzas | OP ejecutada y registros de consumos y horas disponibles. Registrar entrada y comparar costo real con estándar. | Diferencias de cantidades, consumos u horas mantienen el cierre pendiente. | Producto terminado en inventario y costo cerrado con trazabilidad. |

## Indicadores de desempeño

| Indicador | Fórmula | Fuente y periodo | Meta |
|---|---|---|---|
| Cumplimiento de límites | 100 × SKU-almacén con inventario utilizable en rango inclusivo / SKU-almacén activos con política | Inventario y límites, corte semanal | ≥ 92 % |
| Conciliación a la primera | 100 × facturas conciliadas en primer intento / facturas evaluadas por primera vez | Registro de intentos, mensual | ≥ 95 % |
| Cumplimiento presupuestal | 100 × OC emitidas con compromiso dentro del saldo autorizado / OC emitidas | OC y compromisos, mensual | 100 % |
| Utilización de capacidad | 100 × horas efectivas de máquina / horas disponibles programadas | Calendario y partes de máquina, semanal por recurso | 80–90 % |
| Variación absoluta de costo | 100 × valor absoluto de costo real menos estándar / costo estándar | Cierre, materiales, horas y estándar, por OP y reporte mensual | ≤ 4 % |

Cuando el denominador es cero, reportar el indicador como no calculable y registrar la causa.

## Requisitos para Bases de Datos e IA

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

Las bases de datos y el ERP aplican las restricciones transaccionales. Las recomendaciones se registran con entradas, regla, decisión y fecha para auditoría. [Esquema MongoDB](esquemas_bd/esquema_mongodb.js) · [Esquema Neo4j](esquemas_bd/esquema_neo4j.cypher)

## Pruebas y evidencias

Escenarios de aceptación propuestos para el ERP. Los resultados de esta tabla son esperados. La evidencia de diseño está en los cuatro diagramas de esta entrega, los casos de uso y el [catálogo de reglas ISA-95](eventos_isa95/eventos_182483.json).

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
