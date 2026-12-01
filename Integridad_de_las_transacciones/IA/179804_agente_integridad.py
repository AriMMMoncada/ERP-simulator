import json
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import List, Dict, Any

try:
    from neo4j import GraphDatabase
except ImportError:
    GraphDatabase = None


@dataclass
class AlertaIntegridad:
    regla: str
    severidad: str
    entidad_id: str
    detalle: str
    accion_agente: str
    timestamp: str


class AgenteIntegridadTransacciones:
    def __init__(self, uri: str = "", user: str = "", password: str = ""):
        self.driver = None
        if GraphDatabase and uri and user and password:
            self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def cerrar(self):
        if self.driver:
            self.driver.close()

    def evaluar_lote_local(self, documentos: List[Dict[str, Any]], transacciones: List[Dict[str, Any]]) -> Dict[str, Any]:
        alertas: List[AlertaIntegridad] = []
        docs_por_id = {d["id"]: d for d in documentos}
        referencias_vistas = {}

        for tx in transacciones:
            ahora = datetime.now().isoformat()
            tx_id = tx.get("id", "SIN_ID")
            doc_ref = tx.get("documento_id")
            monto = tx.get("monto", 0)
            cantidad = tx.get("cantidad", 0)
            referencia = tx.get("referencia")

            if not doc_ref or doc_ref not in docs_por_id:
                alertas.append(AlertaIntegridad(
                    regla="INT-01: Integridad Referencial",
                    severidad="CRITICA",
                    entidad_id=tx_id,
                    detalle=f"Transaccion sin documento origen valido ({doc_ref})",
                    accion_agente="BLOQUEAR_TRANSACCION",
                    timestamp=ahora
                ))

            if cantidad <= 0 or monto < 0:
                alertas.append(AlertaIntegridad(
                    regla="INT-02: Consistencia de Magnitud",
                    severidad="CRITICA",
                    entidad_id=tx_id,
                    detalle=f"Valores negativos o nulos detectados (cantidad={cantidad}, monto={monto})",
                    accion_agente="CUARENTENA",
                    timestamp=ahora
                ))

            if referencia:
                clave = (referencia, monto, tx.get("tipo"))
                if clave in referencias_vistas:
                    alertas.append(AlertaIntegridad(
                        regla="INT-03: Unicidad Transaccional",
                        severidad="ALTA",
                        entidad_id=tx_id,
                        detalle=f"Duplicidad detectada con {referencias_vistas[clave]} bajo referencia {referencia}",
                        accion_agente="BLOQUEAR_DUPLICADO",
                        timestamp=ahora
                    ))
                else:
                    referencias_vistas[clave] = tx_id

            if doc_ref and doc_ref in docs_por_id:
                doc = docs_por_id[doc_ref]
                if doc.get("tipo") == "FACTURA" and not doc.get("recepcion_id"):
                    alertas.append(AlertaIntegridad(
                        regla="INT-04: Secuencia Documental (Three-Way Match)",
                        severidad="ALTA",
                        entidad_id=tx_id,
                        detalle=f"Factura {doc_ref} carece de recepcion de almacen previa",
                        accion_agente="RETENER_PAGO",
                        timestamp=ahora
                    ))
                if monto > doc.get("monto", 0):
                    alertas.append(AlertaIntegridad(
                        regla="INT-05: Tolerancia Financiera",
                        severidad="CRITICA",
                        entidad_id=tx_id,
                        detalle=f"Monto transaccion ({monto}) excede monto del documento ({doc.get('monto')})",
                        accion_agente="ESCALAR_AUDITORIA",
                        timestamp=ahora
                    ))

        estado_global = "APROBADO" if len(alertas) == 0 else "CON_ANOMALIAS"
        return {
            "agente": "Transaction Integrity Guardian Agent (TIGA)",
            "matricula": "179804",
            "estado_auditoria": estado_global,
            "total_transacciones_evaluadas": len(transacciones),
            "total_alertas": len(alertas),
            "alertas": [asdict(a) for a in alertas]
        }

    def auditar_grafo_neo4j(self) -> List[Dict[str, Any]]:
        if not self.driver:
            return []
        consultas = {
            "INT-01_HUERFANAS": """
                MATCH (t:Transaccion)
                WHERE NOT (t)-[:VINCULADA_A]->(:Documento)
                RETURN t.id AS id, 'Transaccion sin documento origen' AS detalle
            """,
            "INT-02_VALORES_INVALIDOS": """
                MATCH (t:Transaccion)
                WHERE t.cantidad <= 0 OR t.monto < 0
                RETURN t.id AS id, 'Cantidad o monto fuera de rango permitido' AS detalle
            """,
            "INT-03_DUPLICADAS": """
                MATCH (t1:Transaccion), (t2:Transaccion)
                WHERE t1.id < t2.id AND t1.referencia = t2.referencia AND t1.monto = t2.monto
                RETURN t2.id AS id, 'Transaccion duplicada respecto a ' + t1.id AS detalle
            """
        }
        hallazgos = []
        with self.driver.session() as session:
            for regla, query in consultas.items():
                resultado = session.run(query)
                for registro in resultado:
                    hallazgos.append({
                        "regla": regla,
                        "entidad_id": registro["id"],
                        "detalle": registro["detalle"]
                    })
        return hallazgos


def ejecutar_simulacion():
    documentos_prueba = [
        {"id": "REC-2001", "tipo": "RECEPCION", "monto": 5000.0},
        {"id": "FAC-3001", "tipo": "FACTURA", "monto": 5000.0, "recepcion_id": "REC-2001"},
        {"id": "FAC-3002", "tipo": "FACTURA", "monto": 8500.0, "recepcion_id": None}
    ]

    transacciones_prueba = [
        {"id": "TX-9001", "tipo": "ENTRADA_INVENTARIO", "documento_id": "REC-2001", "cantidad": 50, "monto": 5000.0, "referencia": "REF-100"},
        {"id": "TX-9002", "tipo": "SALIDA_INVENTARIO", "documento_id": "DOC-INEXISTENTE", "cantidad": -15, "monto": -1200.0, "referencia": "REF-101"},
        {"id": "TX-9003", "tipo": "PAGO_PROVEEDOR", "documento_id": "FAC-3001", "cantidad": 1, "monto": 5000.0, "referencia": "REF-778"},
        {"id": "TX-9004", "tipo": "PAGO_PROVEEDOR", "documento_id": "FAC-3001", "cantidad": 1, "monto": 5000.0, "referencia": "REF-778"},
        {"id": "TX-9005", "tipo": "PAGO_PROVEEDOR", "documento_id": "FAC-3002", "cantidad": 1, "monto": 9200.0, "referencia": "REF-779"}
    ]

    agente = AgenteIntegridadTransacciones()
    reporte = agente.evaluar_lote_local(documentos_prueba, transacciones_prueba)
    print(json.dumps(reporte, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    ejecutar_simulacion()
