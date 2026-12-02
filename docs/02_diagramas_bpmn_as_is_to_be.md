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
```
## 2. Diagrama To-Be (Flujo Centralizado con ERP Inteligente)
```mermaid
flowchart TD
    subgraph Solicitante ["Solicitante (Comercial / Compras / Business Partner)"]
        A([Inicio: Solicitud de alta o actualización]) --> B[Captura estructurada en portal / módulo único del ERP]
    end

    subgraph IA_ERP ["ERP Inteligente + Agentes de IA"]
        B --> C[Agente IA cruza datos contra el maestro central]
        C --> D{¿Posible duplicado o inconsistencia?}
        D -- Sí --> E[Alerta preventiva y solicitud de revisión/fusión]
        E --> B
        D -- No --> F[Validación automática de campos y vigencia documental]
        F --> G{¿Documentación completa y vigente?}
        G -- No --> H[Retención en estado Pendiente y notificación al solicitante]
        H --> B
        G -- Sí --> I[Agente IA consolida historial de pagos, entregas y calidad]
        I --> J[Evalúa reglas de riesgo crediticio y desempeño]
    end

    subgraph Aprobacion ["Finanzas / Cumplimiento / Administración ERP"]
        J --> K{¿Requiere escalamiento humano?}
        K -- Sí --> L[Revisión y dictamen en expediente único]
        L --> M{¿Aprobado?}
        M -- No --> N[Bloqueo / Rechazo trazable con motivo registrado]
        N --> Z([Fin: Solicitud rechazada])
        M -- Sí --> O[Activar o actualizar expediente maestro único]
        K -- No --> O
    end

    subgraph Maestro ["Repositorio Maestro Centralizado"]
        O --> P[(Base de Datos Única de Business Partners)]
        P --> Q[Disponibilidad inmediata para Ventas, Compras, Almacén y Finanzas]
        Q --> R([Fin: Socio activo con trazabilidad y monitoreo continuo])
    end

    classDef inicioFin fill:#ecfdf5,stroke:#10b981,stroke-width:2px;
    classDef ia fill:#eef2ff,stroke:#6366f1,stroke-width:2px;
    classDef maestro fill:#f0fdfa,stroke:#14b8a6,stroke-width:2px;
    classDef bloqueo fill:#fef2f2,stroke:#ef4444,stroke-width:1.5px;

    class A,R inicioFin;
    class C,F,I,J ia;
    class P,Q maestro;
    class N,Z bloqueo;
