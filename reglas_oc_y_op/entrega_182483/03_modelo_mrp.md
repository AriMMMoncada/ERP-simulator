# BPMN funcional por carriles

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

[Volver al índice](../entrega_final_182483.md)
