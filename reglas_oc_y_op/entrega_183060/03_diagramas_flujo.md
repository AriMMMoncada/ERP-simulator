```markdown
# Diagramas de Flujo Operativos

## 1. Flujo de Consumo de Pronósticos (Forecast Consumption) y Demanda Neta
Evita la sobreproducción al tomar el valor máximo entre el pronóstico y los pedidos reales del mismo periodo (`YYYY-MM`).

```mermaid
flowchart TD
    A([Inicio: Periodo YYYY-MM]) --> B[Cargar Forecast de Ventas del Producto]
    B --> C[Consultar Pedidos Reales Confirmados del Periodo]
    C --> D{¿Pedidos Reales > Forecast?}
    D -- Sí --> E[Demanda Bruta = Pedidos Reales]
    D -- No --> F[Demanda Bruta = Forecast]
    E --> G[Calcular Disponible: stock_fisico - stock_reservado + stock_transito]
    F --> G
    G --> H[Demanda Neta = Demanda Bruta - Disponible]
    H --> I{¿Demanda Neta > 0?}
    I -- No --> J([Fin: Sin requerimiento de producción])
    I -- Sí --> K[Generar Propuesta de OP y Explosión BOM]
    K --> L([Fin: Requerimientos enviados a MRP])
