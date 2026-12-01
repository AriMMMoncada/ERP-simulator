CREATE CONSTRAINT tx_id_unique IF NOT EXISTS
FOR (t:Transaccion) REQUIRE t.id IS UNIQUE;

CREATE CONSTRAINT doc_id_unique IF NOT EXISTS
FOR (d:Documento) REQUIRE d.id IS UNIQUE;

MERGE (oc1:Documento {id: 'OC-1001', tipo: 'ORDEN_COMPRA', monto: 5000.0, estado: 'APROBADA'})
MERGE (rec1:Documento {id: 'REC-2001', tipo: 'RECEPCION', monto: 5000.0, estado: 'COMPLETADA'})
MERGE (fac1:Documento {id: 'FAC-3001', tipo: 'FACTURA', monto: 5000.0, estado: 'PAGADA'})
MERGE (tx1:Transaccion {id: 'TX-9001', tipo: 'ENTRADA_INVENTARIO', cantidad: 50, monto: 5000.0, fecha: '2026-11-28'})
MERGE (oc1)-[:GENERA]->(rec1)
MERGE (rec1)-[:RESPALDADA_POR]->(fac1)
MERGE (tx1)-[:VINCULADA_A]->(rec1);

MERGE (fac_anomala:Documento {id: 'FAC-3002', tipo: 'FACTURA', monto: 8500.0, estado: 'PENDIENTE'})
MERGE (tx_huerfana:Transaccion {id: 'TX-9002', tipo: 'SALIDA_INVENTARIO', cantidad: -15, monto: -1200.0, fecha: '2026-11-29'})
MERGE (tx_duplicada_1:Transaccion {id: 'TX-9003', tipo: 'PAGO_PROVEEDOR', referencia: 'REF-778', monto: 3200.0, fecha: '2026-11-30'})
MERGE (tx_duplicada_2:Transaccion {id: 'TX-9004', tipo: 'PAGO_PROVEEDOR', referencia: 'REF-778', monto: 3200.0, fecha: '2026-11-30'});

MATCH (t:Transaccion)
WHERE NOT (t)-[:VINCULADA_A]->(:Documento)
RETURN t.id AS transaccion_huerfana, t.tipo AS tipo, t.monto AS monto;

MATCH (t:Transaccion)
WHERE t.cantidad <= 0 OR t.monto < 0
RETURN t.id AS transaccion_invalida, t.cantidad AS cantidad, t.monto AS monto;

MATCH (t1:Transaccion), (t2:Transaccion)
WHERE t1.id < t2.id
  AND t1.referencia IS NOT NULL
  AND t1.referencia = t2.referencia
  AND t1.monto = t2.monto
RETURN t1.id AS original, t2.id AS duplicada, t1.referencia AS referencia, t1.monto AS monto;

MATCH (f:Documento {tipo: 'FACTURA'})
WHERE NOT (:Documento {tipo: 'RECEPCION'})-[:RESPALDADA_POR]->(f)
RETURN f.id AS factura_sin_recepcion, f.monto AS monto;
