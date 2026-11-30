-- ============================================================================
-- PROYECTO INTEGRADOR ERP INTELIGENTE - MÓDULO BILL OF MATERIALS (BOM)
-- COMPONENTE: Issue 2 - Estructura Relacional BOM, Ciclo de Vida y Vigencias
-- MATRÍCULA: 185003
-- RAMA: feature/185003
-- DEPENDENCIAS: Requiere ejecución previa de 01_catalogos_maestros.sql
-- MOTOR: PostgreSQL 14+
-- ============================================================================

-- Extensión necesaria para restricciones de exclusión temporal (GiST)
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- 1. CABECERA DEL BILL OF MATERIALS (BOM_CABECERA)

CREATE TABLE IF NOT EXISTS bom_cabecera (
    bom_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    parent_sku VARCHAR(50) NOT NULL
        REFERENCES articulos(sku) ON DELETE RESTRICT,
    version_codigo VARCHAR(20) NOT NULL,
    cantidad_base NUMERIC(14, 4) NOT NULL DEFAULT 1.0000
        CHECK (cantidad_base > 0),
    uom_id VARCHAR(10) NOT NULL
        REFERENCES unidades_medida(uom_id) ON DELETE RESTRICT,
    estado VARCHAR(15) NOT NULL DEFAULT 'BORRADOR'
        CHECK (estado IN ('BORRADOR', 'ACTIVO', 'INACTIVO', 'OBSOLETO')),
    fecha_inicio TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_fin TIMESTAMPTZ NULL,
    notas_ingenieria TEXT NULL,
    usuario_creacion VARCHAR(100) NOT NULL,
    usuario_aprobacion VARCHAR(100) NULL,
    fecha_aprobacion TIMESTAMPTZ NULL,
    version_concurrencia INT NOT NULL DEFAULT 1
        CHECK (version_concurrencia >= 1),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_parent_version UNIQUE (parent_sku, version_codigo),
    CONSTRAINT chk_rango_fechas CHECK (fecha_fin IS NULL OR fecha_fin > fecha_inicio),
    CONSTRAINT chk_auditoria_aprobacion CHECK (
        (estado = 'BORRADOR' AND usuario_aprobacion IS NULL AND fecha_aprobacion IS NULL) OR
        (estado <> 'BORRADOR' AND usuario_aprobacion IS NOT NULL AND fecha_aprobacion IS NOT NULL)
    ),

    -- RN06 / RN-08: Impide el traslape de vigencias entre versiones ACTIVAS del mismo SKU padre
    CONSTRAINT no_traslape_versiones_activas
        EXCLUDE USING gist (
            parent_sku WITH =,
            tstzrange(fecha_inicio, COALESCE(fecha_fin, 'infinity'::TIMESTAMPTZ), '[)') WITH &&
        ) WHERE (estado = 'ACTIVO')
);

COMMENT ON TABLE bom_cabecera IS 'Encabezado de versiones de Lista de Materiales con ciclo de vida y control de vigencia temporal sin traslapes.';

-- 2. DETALLE DEL BILL OF MATERIALS (BOM_DETALLE)

CREATE TABLE IF NOT EXISTS bom_detalle (
    linea_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    bom_id BIGINT NOT NULL
        REFERENCES bom_cabecera(bom_id) ON DELETE RESTRICT,
    component_sku VARCHAR(50) NOT NULL
        REFERENCES articulos(sku) ON DELETE RESTRICT,
    cantidad NUMERIC(14, 4) NOT NULL
        CHECK (cantidad > 0),
    uom_id VARCHAR(10) NOT NULL
        REFERENCES unidades_medida(uom_id) ON DELETE RESTRICT,
    scrap_merma NUMERIC(5, 4) NOT NULL DEFAULT 0.0000
        CHECK (scrap_merma >= 0.0000 AND scrap_merma < 1.0000),
    notas_posicion VARCHAR(100) NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_bom_componente UNIQUE (bom_id, component_sku)
);

COMMENT ON TABLE bom_detalle IS 'Líneas de componentes requeridos por cabecera BOM con cantidad estándar, merma [0, 1) y UOM.';

-- 3. ÍNDICES DE RENDIMIENTO (EXPLOSIÓN, VIGENCIAS Y GRAFO DAG)

CREATE INDEX IF NOT EXISTS idx_bom_cabecera_vigencia
    ON bom_cabecera (parent_sku, estado, fecha_inicio, fecha_fin);

CREATE INDEX IF NOT EXISTS idx_bom_cabecera_borradores
    ON bom_cabecera (parent_sku, created_at DESC)
    WHERE estado = 'BORRADOR';

CREATE INDEX IF NOT EXISTS idx_bom_detalle_cabecera
    ON bom_detalle (bom_id);

CREATE INDEX IF NOT EXISTS idx_bom_detalle_componente
    ON bom_detalle (component_sku);