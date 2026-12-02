# Control de Cambios de Ingeniería (ECO) y Trazabilidad Histórica de Hojas de Ruta

**Matrícula:** 184219 · **Módulo:** Rutas · **Materia:** Bases de Datos
**Proyecto:** ERP Inteligente – TechAssembly S.A. (Gaming PC)

Componente de base de datos que controla **cómo cambia una hoja de ruta liberada**: quién pide el cambio y por qué, quién lo aprueba, qué operaciones cambian, desde cuándo aplica, qué órdenes afecta y cómo se ve la ruta en cualquier fecha. Extiende `Rutas/Scheme.sql` sin modificar sus tablas.

---

## 1. Problema

`Scheme.sql` guarda versiones de una hoja (`numero`, `version`, `hoja_origen_id`) y el historial de estatus, pero:

| Hueco | Consecuencia |
|---|---|
| Una hoja **LIBERADA** se puede editar con un `UPDATE` (RN-13 no se valida en la BD) | Las órdenes y los costos se calculan con estándares que cambiaron sin control |
| No existe una **solicitud de cambio**: no se sabe por qué, quién ni desde cuándo cambió una versión | Los agentes (tiempos 174578, cuellos 175329) proponen cambios, pero no hay dónde registrarlos ni aprobarlos |
| No se pueden **comparar dos versiones** | Nadie sabe qué etapas cambiaron ni cuánto tiempo o costo agregan |
| Al liberar una versión nueva la anterior **sigue vigente** (sus fechas no se cierran) | RN-14 puede encontrar dos versiones vigentes para la misma fecha |
| No hay **bitácora de cambios** por columna | No se puede reconstruir quién cambió un tiempo estándar |
| No se sabe qué **órdenes abiertas** se ven afectadas por un cambio | Se planea con la versión equivocada |

## 2. Objetivo

1. Registrar cada cambio de ingeniería (ECO) con motivo, origen, prioridad, fecha de efectividad, aprobación y detalle por operación.
2. Generar la versión siguiente **solo** a partir de un ECO aprobado, con secuencia correlativa (C1, D3) y copia de materiales, recursos y asignaciones.
3. Cerrar automáticamente la vigencia de la versión anterior y consultar qué versión aplicaba en cualquier fecha.
4. Comparar versiones, estimar el impacto en tiempo, costo y órdenes abiertas, y auditar cada cambio.
5. Publicar el linaje de versiones en un **Knowledge Graph** (Neo4j) para los agentes.

---

## 3. Modelo entidad-relación

Las entidades sin atributos pertenecen a `Scheme.sql`; las nuevas empiezan con `eco_`.

```mermaid
erDiagram
    hoja_ruta ||--o{ hoja_ruta : "hoja_origen_id"
    hoja_ruta ||--|{ hoja_ruta_operacion : "contiene"
    hoja_ruta ||--o{ orden_produccion : "usa"
    etapa_ruta ||--o{ hoja_ruta_operacion : "etapa"
    centro_trabajo ||--o{ hoja_ruta_operacion : "centro"
    usuario ||--o{ eco_solicitud : "solicita / aprueba"

    hoja_ruta ||--o{ eco_solicitud : "version base"
    hoja_ruta |o--o| eco_solicitud : "version generada"
    eco_solicitud ||--|{ eco_detalle : "cambios"
    etapa_ruta ||--o{ eco_detalle : "etapa afectada"
    centro_trabajo |o--o{ eco_detalle : "centro nuevo"
    eco_solicitud |o--o{ eco_auditoria : "cambios ligados"
    hoja_ruta ||--o{ eco_auditoria : "bitacora"

    eco_solicitud {
        int eco_id PK
        varchar folio UK
        int hoja_ruta_id FK "version base"
        int hoja_ruta_nueva_id FK "version generada"
        varchar tipo_cambio "TIEMPO, CENTRO_TRABAJO, SECUENCIA, OPERACION, MIXTO"
        varchar origen "MANUAL, AGENTE_TIEMPOS, AGENTE_CUELLOS, CALIDAD, PROVEEDOR"
        varchar prioridad
        varchar motivo
        varchar estatus
        date fecha_efectividad
        int solicitado_por FK
        int aprobado_por FK
    }
    eco_detalle {
        int eco_detalle_id PK
        int eco_id FK
        varchar accion "AGREGAR, MODIFICAR, ELIMINAR"
        int etapa_ruta_id FK
        int secuencia_destino
        int centro_trabajo_id FK
        numeric tiempo_preparacion_min
        numeric tiempo_ejecucion_min
        int dias_espera
    }
    eco_auditoria {
        bigint auditoria_id PK
        varchar tabla
        char operacion "I, U, D"
        int registro_id
        int hoja_ruta_id
        int eco_id FK
        jsonb datos_anteriores
        jsonb datos_nuevos
        jsonb cambios "solo columnas modificadas"
        timestamptz fecha
    }
```

### Ciclo de vida del ECO

```mermaid
stateDiagram-v2
    [*] --> ABIERTA : alta (version base LIBERADA y la ultima)
    ABIERTA --> EN_REVISION : con al menos un detalle
    ABIERTA --> CANCELADA
    EN_REVISION --> APROBADA : aprobador distinto del solicitante (RN-12)
    EN_REVISION --> RECHAZADA : con comentario
    EN_REVISION --> ABIERTA : regresa a correccion
    APROBADA --> IMPLEMENTADA : solo fn_eco_implementar
    APROBADA --> CANCELADA
    IMPLEMENTADA --> [*] : version N+1 en BORRADOR
    RECHAZADA --> [*]
    CANCELADA --> [*]
```

La versión que genera el ECO sigue el flujo normal de `Scheme.sql` (`BORRADOR → EN_REVISION → LIBERADA`). Al liberarse, la versión anterior queda con `vigente_hasta = vigente_desde_nueva - 1`.

---

## 4. Objetos implementados

### Tablas

| Tabla | Propósito |
|---|---|
| `eco_solicitud` | Solicitud de cambio: versión base y generada, tipo, origen (manual o agente), prioridad, motivo, estatus, efectividad, solicitante y aprobador |
| `eco_detalle` | Qué cambia por etapa: `AGREGAR`, `MODIFICAR` (solo las columnas no nulas) o `ELIMINAR`, y la posición destino |
| `eco_auditoria` | Bitácora JSONB de `INSERT/UPDATE/DELETE` sobre `hoja_ruta` y `hoja_ruta_operacion`, ligada al ECO |

### Vistas

| Vista | Uso |
|---|---|
| `vw_eco_pendientes` | ECO en proceso con días abiertos, días para la efectividad, delta de tiempo estimado y órdenes abiertas |
| `vw_eco_linaje_versiones` | Cada versión con su origen, el ECO que la creó y el delta contra la anterior |
| `vw_eco_versiones_solapadas` | Control de calidad: versiones liberadas con vigencias traslapadas (debe estar vacía) |
| `vw_eco_cambios_sin_eco` | Control de calidad: cambios a versiones 2+ que no quedaron ligados a un ECO |
| `mv_eco_indicadores` | **Vista materializada** mensual por origen: total, implementados, rechazados, % de rechazo, horas promedio de implementación y minutos agregados. Tiene índice único para `REFRESH ... CONCURRENTLY` |

### Funciones y procedimientos

| Función | Descripción |
|---|---|
| `fn_eco_implementar(eco, usuario)` | Crea la versión N+1 en `BORRADOR`, aplica el detalle, reenumera 1..n, copia materiales, recursos y asignaciones, registra en `hoja_ruta_historial` y marca el ECO `IMPLEMENTADA` |
| `fn_eco_comparar_versiones(a, b)` | Diff por etapa: `AGREGADA`, `ELIMINADA`, `MODIFICADA`, `REORDENADA`, `SIN_CAMBIO`, con delta de tiempo y costo |
| `fn_eco_ruta_vigente(numero, fecha)` | Versión que aplicaba en una fecha (consulta *as-of*) |
| `fn_eco_impacto_ordenes(eco)` | Órdenes abiertas sobre la versión base y la acción sugerida (conservar por F3 o recrear) |
| `fn_eco_delta_tiempo(eco)` | Minutos que el ECO agrega o quita al Total Run Time |
| `fn_eco_costo_estandar(prep, ejec, costo_hora)` | Costo estándar de una operación |

### Triggers

| Trigger | Tabla | Regla |
|---|---|---|
| `tr_eco_proteger_operacion` (+ `_material`, `_recurso`) | `hoja_ruta_operacion*` | **RN-13**: solo una hoja en `BORRADOR` se edita |
| `tr_eco_auditar_hoja_ruta`, `tr_eco_auditar_operacion` | `hoja_ruta`, `hoja_ruta_operacion` | Bitácora con solo las columnas que cambiaron y el `eco_id` de la sesión |
| `tr_eco_validar_alta` | `eco_solicitud` | Base `LIBERADA` y la última; efectividad posterior a su vigencia; un solo ECO en proceso por versión |
| `tr_eco_validar_transicion` | `eco_solicitud` | Máquina de estados; `IMPLEMENTADA` solo desde `fn_eco_implementar` |
| `tr_eco_validar_detalle` | `eco_detalle` | Solo en `ABIERTA`; la etapa existe (`MODIFICAR`/`ELIMINAR`) o no existe (`AGREGAR`); centro activo |
| `tr_eco_cerrar_vigencia_anterior` | `hoja_ruta` | Al liberar, cierra la vigencia anterior y rechaza traslapes |

### Índices

| Índice | Tipo | Motivo |
|---|---|---|
| `ix_eco_solicitud_pendiente` | B-tree **parcial** | Los agentes solo consultan ECO en proceso |
| `ix_eco_auditoria_fecha` | **BRIN** | La bitácora solo crece y se consulta por rangos de fecha |
| `ix_eco_auditoria_cambios` | **GIN** (JSONB) | Buscar qué columna cambió: `cambios ? 'tiempo_ejecucion_min'` |
| `ix_eco_auditoria_eco` | B-tree parcial | Cambios ligados a un ECO |
| `ix_hoja_ruta_numero_vigencia` | B-tree | Selección de versión por número y fecha (RN-14, *as-of*) |
| `ux_mv_eco_indicadores` | Único | Permite `REFRESH MATERIALIZED VIEW CONCURRENTLY` |

### Restricciones y reglas de integridad

- **RN-12** `ck_eco_segregacion`: quien solicita no aprueba.
- `ck_eco_aprobacion`, `ck_eco_implementacion` y `ck_eco_rechazo`: cada estatus exige sus datos (aprobador, versión generada, comentario).
- `ck_eco_detalle_agregar` / `ck_eco_detalle_modificar`: `AGREGAR` exige posición, centro y tiempo; `MODIFICAR` exige al menos un cambio.
- `uq_eco_detalle_etapa`: una etapa aparece una sola vez por ECO.
- **C1 / D3**: la versión nueva siempre queda con secuencia 1..n.
- **RN-14 / F3**: las vigencias no se traslapan; las órdenes conservan su versión y se sugiere recrear las planificadas posteriores a la efectividad.

---

## 5. Knowledge Graph (Neo4j)

```mermaid
flowchart LR
    ECO((ECO)) -- MODIFICA --> V1[RutaVersion v1]
    ECO -- GENERA --> V2[RutaVersion v2]
    V2 -- DERIVA_DE --> V1
    ECO -- "CAMBIA {accion, delta_min}" --> E[EtapaRuta]
    V1 -- "INCLUYE {secuencia, centro, tiempo_min, costo}" --> E
    V2 -- INCLUYE --> E
    O[OrdenProduccion] -- USA_VERSION --> V1
```

`sync_eco_neo4j.py` lee PostgreSQL y ejecuta `eco_rutas_grafo.cypher` (restricciones, carga idempotente con `MERGE` y consultas). Al final valida que el grafo tenga exactamente los mismos conteos que PostgreSQL.

| Consulta Cypher | Decisión que soporta |
|---|---|
| Q1 Linaje de versiones | Explicar de dónde viene cada versión y qué ECO la produjo |
| Q2 Versión vigente a una fecha | Con qué versión crear una orden (RN-14) |
| Q3 Cadena completa de cambios | Tiempo acumulado agregado o quitado por todos los ECO |
| Q4 Diferencias entre versiones consecutivas | Revisar solo las etapas que cambiaron |
| Q5 Órdenes impactadas por un ECO | Recrear órdenes planificadas posteriores a la efectividad |
| Q6 Etapas con más solicitudes | Priorizar estudios de tiempos en etapas inestables |
| Q7 ECO en proceso con su alcance | Qué ECO revisar primero |

---

## 6. Consultas SQL para los agentes (`06_eco_consultas_agentes.sql`)

| # | Consulta | Decisión soportada |
|---|---|---|
| C1 | ECO pendientes por prioridad y efectividad | `ESCALAR` si vence en < 7 días o afecta órdenes abiertas |
| C2 | Versión vigente a una fecha | Versión con la que se crea la orden |
| C3 | Diferencias v1 contra v2 | Aprobar o rechazar según tiempo y costo |
| C4 | Costo estándar y tiempo por versión | Alertar si una versión sube el costo más de 5 % |
| C5 | Órdenes afectadas por un ECO | Conservar (F3) o recrear |
| C6 | Evolución de una etapa entre versiones | Detectar estándares inestables |
| C7 | Etapas con más solicitudes de cambio | Priorizar mejoras de método |
| C8 | Bitácora del Total Run Time (GIN) | Reconstruir quién cambió qué y con qué ECO |
| C9 | Calidad: traslapes y cambios sin ECO | Bloquear la planeación si hay traslapes |
| C10 | Indicadores (vista materializada) | Medir el proceso de cambios |

## 7. Relación con los agentes inteligentes

```
Componente:
Control de Cambios de Ingeniería (ECO)

Consulta SQL:
SELECT * FROM fn_eco_impacto_ordenes(
    (SELECT eco_id FROM eco_solicitud WHERE folio = 'ECO-2026-001'));

Decisión Soportada:
Recrear con la versión nueva las órdenes planificadas que inician
después de la efectividad; las liberadas conservan su ruta (F3).
```

```
Componente:
Consulta "as-of" de hojas de ruta

Consulta SQL:
SELECT * FROM fn_eco_ruta_vigente('RUTA-GAMING-PC', DATE '2026-12-20');

Decisión Soportada:
Elegir la versión correcta al crear una orden de producción (RN-14).
```

```
Componente:
Bandeja de cambios para el agente de desviación de tiempos (174578)

Consulta SQL:
INSERT INTO eco_solicitud (folio, hoja_ruta_id, tipo_cambio, origen, motivo,
                           fecha_efectividad, solicitado_por) VALUES (...);
SELECT * FROM vw_eco_pendientes;

Decisión Soportada:
El agente deja su propuesta de versión como ECO (origen AGENTE_TIEMPOS);
el Jefe de producción la aprueba y fn_eco_implementar genera la versión.
```

| Agente / trabajo del módulo | Cómo usa este componente |
|---|---|
| Desviación de tiempos (174578) | Registra su "versión + 1" como ECO `AGENTE_TIEMPOS`; RN-12 y RN-13 se validan en la BD |
| Cuellos de botella (175329) | Registra reasignaciones de centro como ECO `AGENTE_CUELLOS` y consulta su impacto |
| Orquestador de hojas de ruta (178920) | Versiona con `fn_eco_implementar` en lugar de copiar a mano |
| Programación y costeo (184814) | Usa `fn_eco_ruta_vigente` para programar con la versión correcta |
| RutaGuard (182735) | Consulta `fn_eco_impacto_ordenes` antes de autorizar despachos |

---

## 8. Pruebas (`05_eco_pruebas.sql`)

33 pruebas en una transacción que se deshace al final (`ROLLBACK`). Cada una imprime `OK` o detiene la ejecución con `FALLO`.

| Grupo | Pruebas |
|---|---|
| RN-13 versión liberada | T01–T03: editar, borrar o agregar material a una versión liberada se rechaza |
| Alta del ECO | T04–T08: base no vigente, dos ECO en proceso, efectividad inválida, motivo vacío; cancelación |
| Estados y detalle | T09–T18: transiciones inválidas, revisión sin detalle, etapa repetida o inexistente, centro inactivo, delta estimado, RN-12, implementar sin aprobar o sin la función |
| Implementación | T19–T24: versión 3 en `BORRADOR`, secuencia 1..n, Total Run Time 205 min, copia de materiales, recursos y asignación, historial y auditoría ligada al ECO |
| Comparación y auditoría | T25–T27: diff v2 contra v3 (-20 min), JSONB con solo la columna cambiada, cambios sin ECO |
| Vigencias | T28–T31: cierre de vigencia, consulta *as-of*, RN-14 contra versión vencida, traslape rechazado |
| Impacto e indicadores | T32–T33: OP-001 conserva, OP-002 se recrea, OP-003 conserva (+15 min); vista materializada consistente |

## 9. Cómo ejecutarlo

Requiere PostgreSQL 16, Neo4j 5 y Python 3.12 (`pip install "psycopg[binary]" neo4j`).

```bash
export PGDATABASE=erp_rutas DIR=Rutas/184219-baseDatosRutas
psql -v ON_ERROR_STOP=1 -f Rutas/Scheme.sql
for f in 01_eco_schema 02_eco_funciones_triggers 03_eco_vistas 04_eco_datos_prueba \
         05_eco_pruebas 06_eco_consultas_agentes 07_eco_inventario_objetos; do
  psql -v ON_ERROR_STOP=1 -f "$DIR/$f.sql"
done
NEO4J_PASSWORD=... python "$DIR/sync_eco_neo4j.py"
```

En GitHub Actions lo ejecuta `.github/workflows/rutas_eco_184219.yml` con servicios de PostgreSQL 16 y Neo4j 5.26, y publica el artefacto `evidencias-eco-184219`.

## 10. Evidencias

| Archivo | Contenido |
|---|---|
| `evidencias/01_creacion_objetos.txt` | Creación del esquema e inventario de tablas, vistas, índices, funciones y triggers |
| `evidencias/02_pruebas_sql.txt` | Salida de las 33 pruebas |
| `evidencias/03_consultas_sql.txt` | Resultado de las 10 consultas para agentes |
| `evidencias/04_neo4j_cypher.txt` | Carga al grafo, 7 consultas Cypher y validación contra PostgreSQL |

## 11. Archivos

| Archivo | Descripción |
|---|---|
| `01_eco_schema.sql` | Tablas, restricciones e índices |
| `02_eco_funciones_triggers.sql` | Triggers y funciones |
| `03_eco_vistas.sql` | Vistas y vista materializada |
| `04_eco_datos_prueba.sql` | Escenario Gaming PC con 3 ECO |
| `05_eco_pruebas.sql` | 33 pruebas automáticas |
| `06_eco_consultas_agentes.sql` | 10 consultas para agentes |
| `07_eco_inventario_objetos.sql` | Inventario de objetos creados |
| `eco_rutas_grafo.cypher` | Modelo, carga y consultas del Knowledge Graph |
| `sync_eco_neo4j.py` | Sincronización PostgreSQL → Neo4j |
