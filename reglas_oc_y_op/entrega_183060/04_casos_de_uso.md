```markdown
# Casos de Uso y Segregación de Funciones (RBAC)

## 1. Diagrama de Casos de Uso por Actor

```mermaid
flowchart LR
    subgraph Actores
        COM[Comprador]
        PLN[Planeador de Producción]
        ALM[Almacenista]
        FIN[Finanzas / CxP]
        OPE[Operador de Línea]
    end

    subgraph Sistema_MRP [Módulo MRP - Control RBAC]
        UC1(CU-01: Gestionar Órdenes de Compra Pendientes)
        UC2(CU-02: Planear y Liberar Órdenes de Producción)
        UC3(CU-03: Confirmar Recepción Física de OC)
        UC4(CU-04: Ejecutar Manufactura en Estación)
        UC5(CU-05: Reportar Cierre de OP e Ingreso PT)
        UC6(CU-06: Autorizar Pago de OC Recibida)
    end

    COM --> UC1
    PLN --> UC2
    ALM --> UC3
    OPE --> UC4
    ALM --> UC5
    FIN --> UC6
    FIN -. Consulta Solo Lectura .-> UC3
