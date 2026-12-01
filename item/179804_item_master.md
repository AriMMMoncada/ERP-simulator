# Documentación Funcional ERP: Gestión del Item Master 

**Nombre:** 179804  
**Materia:** Sistemas ERP  
**Proyecto:** ERP Simulator  
**Proceso:** Gestión y Optimización del Ciclo de Vida del Item Master  

---

## 1. Descripción General y Alcance
El proceso de **Gestión del Item Master** controla la creación, parametrización, validación, actualización y baja lógica de todos los artículos (materias primas, subensambles, productos terminados y refacciones) dentro del ERP. Su correcta administración es crítica porque alimenta directamente la explosión de materiales (BOM), la planeación de requerimientos (MRP), las compras, el control de inventarios y la valuación contable.

---

## 2. Modelado del Proceso (Diagramas)

### 2.1 Diagrama de Flujo Actual (As-Is) vs. Optimizado (To-Be)

#### Proceso Actual (As-Is)
```mermaid
flowchart TD
    A[Área Solicitante envía correo] --> B[Admin ERP captura SKU manualmente]
    B --> C[Activación inmediata sin validaciones]
    C --> D{¿Datos completos?}
    D -- No --> E[Corrección reactiva tras falla en MRP/Compras]
    D -- Sí --> F[Operación normal]
    E --> F
