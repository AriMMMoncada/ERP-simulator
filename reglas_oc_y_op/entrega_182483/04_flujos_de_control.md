# Flujos de control

## Aprobación de compra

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

## Conciliación de tres vías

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

## Liberación, ejecución y cierre de producción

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

[Volver al índice](../entrega_final_182483.md)
