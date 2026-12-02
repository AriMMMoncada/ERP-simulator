# Diagramas de Proceso BPMN — As-Is y To-Be (Business Partners)

Este documento presenta el flujo fragmentado actual (**As-Is**) y el flujo centralizado objetivo (**To-Be**) para la gestión de Business Partners en el ERP Inteligente.

---

## 1. Diagrama As-Is (Flujo Fragmentado Actual)

```mermaid
flowchart TD
    subgraph Solicitante ["Área Solicitante (Comercial / Compras / Otras Áreas)"]
        A([Inicio: Solicitud de alta o actualización de Socio]) --> B[Envía datos y documentos por correo, chat o archivos locales]
    end

    subgraph Registro ["Captura Dispersa sin Fuente Única"]
        B --> C[Analista captura información en hojas de cálculo o módulos aislados]
        C --> D[(Archivos y tablas locales sin sincronización)]
        D --> E[Aparición de duplicados, errores de captura y datos incompletos]
    end

    subgraph Revision ["Validación Manual y Desconectada"]
        E --> F[Finanzas revisa pagos e historial crediticio en múltiples archivos]
        E --> G[Cumplimiento / Calidad valida documentos fiscales y legales manualmente]
        E --> H[Almacén y Compras registran incidencias en notas o tablas separadas]
    end

    subgraph Decision ["Cierre y Operación con Baja Visibilidad"]
        F --> I{¿Información completa y consistente?}
        G --> I
        H --> I
        I -- No --> J[Retrasos, búsquedas manuales y criterios inconsistentes]
        J --> F
        I -- Sí --> K[Aprobación o rechazo tardío sin contexto consolidado]
        K --> L([Fin: Alta/actualización con riesgo operativo y cuellos de botella])
    end

    classDef inicioFin fill:#fef2f2,stroke:#ef4444,stroke-width:2px;
    classDef datos fill:#fffbeb,stroke:#f59e0b,stroke-width:2px;
    classDef alerta fill:#fff1f2,stroke:#e11d48,stroke-width:1.5px;

    class A,L inicioFin;
    class D datos;
    class E,J alerta;
