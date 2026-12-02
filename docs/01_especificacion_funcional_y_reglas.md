# Especificación Funcional y Reglas de Negocio — Gestión de Business Partners

**Matrícula:** 177301  
**Issue vinculado:** `#217` (`[Plan de trabajo] Business Partners - 177301`)  
**Rama de trabajo:** `feature/177301`  
**Tema General:** Proyecto Integrador ERP Inteligente — Gestión Integral de Business Partners

---

## 1. Resumen y Alcance

El presente documento define los requerimientos funcionales, reglas operativas, indicadores de desempeño (KPIs), necesidades de base de datos y capacidades de agentes inteligentes para la **Gestión Integral de Business Partners** (clientes, proveedores y distribuidores) dentro del **ERP Inteligente**.

Su propósito es eliminar la fragmentación de información en hojas de cálculo, correos y archivos sueltos mediante un **repositorio maestro centralizado** con ciclo de vida controlado, validaciones preventivas y trazabilidad completa de crédito, documentos y desempeño.

---

## 2. Actores Involucrados

- **Business Partner** (Cliente / Proveedor / Distribuidor)
- **Ejecutivo Comercial / Comprador**
- **Finanzas y Crédito**
- **Almacén / Logística**
- **Cumplimiento Legal / Calidad**
- **Agente Inteligente de Riesgo y Abastecimiento**
- **Administrador del ERP**

---

## 3. Reglas de Negocio Definidas

- **RN-01 (Unicidad del Expediente):** Ningún Business Partner puede aprobarse ni pasar a estado *Activo* si coincide su identificador fiscal/legal o presenta alta similitud de razón social, contacto o dirección frente a registros existentes en el maestro centralizado sin que se resuelva previamente la posible duplicidad.
- **RN-02 (Completitud y Vigencia Documental):** Un socio de negocio no puede operar como *Activo* si carece de documentación fiscal o legal obligatoria o si alguno de sus documentos requeridos se encuentra vencido.
- **RN-03 (Control Crediticio Basado en Historial Consolidado):** Toda asignación o ajuste de línea de crédito debe evaluar el historial unificado de pagos, antigüedad de saldos, cartera vencida y comportamiento previo; cuando se superen los umbrales definidos, el caso se escala a Finanzas y Crédito.
- **RN-04 (Trazabilidad de Incidencias y Desempeño):** Toda incidencia de entrega, calidad, cobranza o actualización de datos debe registrarse vinculada al identificador único del Business Partner para actualizar su perfil y métricas de desempeño.
- **RN-05 (Bloqueo Preventivo y Escalamiento):** Ante vencimiento documental crítico, riesgo crediticio elevado o caídas relevantes en el desempeño, el ERP restringe operaciones sensibles según el rol del socio y notifica a las áreas responsables.

---

## 4. Indicadores de Desempeño (KPIs)

| KPI | Fórmula | Meta Inicial |
| :--- | :--- | :--- |
| **Tasa de centralización y completitud del maestro** | `(Socios con expediente único y campos/documentos obligatorios completos / Total de socios activos) × 100` | `≥ 95%` |
| **Tiempo de ciclo de alta y consulta** | `Promedio de (Fecha/hora de cierre de alta o consulta − Fecha/hora de solicitud)` | Reducir `≥ 40%` vs. línea base actual |
| **Tasa de duplicidad y error en datos maestros** | `(Registros duplicados o con inconsistencias detectadas / Total de registros en el maestro) × 100` | `< 2%` |
| **Cumplimiento de entregas a tiempo (OTIF)** | `(Entregas completas y a tiempo / Total de entregas programadas) × 100` | `≥ 92%` |
| **Días de cartera vencida y tiempo de evaluación crediticia** | Días promedio de atraso en cuentas por cobrar / Tiempo promedio de dictamen de crédito | Reducir `≥ 25%` días de atraso y `≥ 35%` tiempo de respuesta |

---

## 5. Relación con Inteligencia Artificial

Los agentes inteligentes operan sobre el expediente maestro centralizado para apoyar las decisiones del negocio:

- **Detección preventiva de duplicados e inconsistencias:** Cruza altas y actualizaciones contra el repositorio central antes de guardar o aprobar, alertando sobre posibles duplicados o datos contradictorios.
- **Consolidación automática del perfil del socio:** Agrupa información de pagos, entregas y calidad dentro del perfil único del Business Partner para evitar revisiones manuales dispersas.
- **Alertas tempranas y recomendaciones de decisión:** Genera avisos preventivos por vencimientos documentales, deterioro de desempeño o riesgo crediticio, proponiendo recomendaciones de crédito o abastecimiento y escalando a aprobación humana cuando corresponde.

---

## 6. Relación con Base de Datos

### Entidades / Tablas principales
- `business_partner`: Identificador único, identificador fiscal/legal, razón social/nombre comercial, rol/tipo (*cliente*, *proveedor*, *distribuidor*) y estado del ciclo de vida.
- `bp_contacto_direccion`: Contactos principales, correos/teléfonos y direcciones vinculadas al socio.
- `bp_documento`: Documentos fiscales, legales y de calidad, fechas de emisión/vigencia y estado de validación.
- `bp_condicion_comercial_credito`: Términos comerciales, límite de crédito, saldo utilizado, días de crédito y estatus crediticio.
- `bp_historial_evento`: Bitácora unificada de pagos, incidencias de entrega/calidad, alertas de IA, cambios de estado y auditoría.

### Consultas requeridas
- Búsqueda de coincidencias o posibles duplicados por identificador fiscal, razón social o datos clave.
- Consulta integral del expediente de un Business Partner (datos generales, documentos, crédito y métricas de desempeño).
- Listado de socios con documentación vencida o próxima a vencer.
- Identificación de socios con riesgo crediticio, cartera vencida o desempeño por debajo del umbral esperado.
