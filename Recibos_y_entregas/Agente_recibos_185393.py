# Agente de validacion de recepcion de compras
# Autor: David Torres Almendarez - Matricula 185393
# Equipo: recibos_y_entregas

import os
import sys
import time
from neo4j import GraphDatabase

CARPETA = os.path.dirname(os.path.abspath(__file__))
RUTA_CYPHER = os.path.join(CARPETA, "consultas.cypher")


# ---------------------------------------------------------------
# 1. REGLAS DEL AGENTE (sistema experto, no usa base de datos)
# ---------------------------------------------------------------

def crear_respuesta(evento, decision, mensaje, regla, accion):
    respuesta = {
        "id_mensaje": evento.get("id_mensaje"),
        "decision": decision,
        "mensaje": mensaje,
        "regla": regla,
        "accion_sugerida": accion
    }
    return respuesta


def validar_recepcion(evento, orden, proveedor):

    # Regla 1: la orden debe existir
    if not orden:
        return crear_respuesta(
            evento, "RECHAZAR",
            "No se encontró la orden de compra.",
            "Existencia de la orden",
            "Verificar el número de orden de compra."
        )

    # Regla 2: la orden debe estar aprobada
    if orden["status"] != "Approved":
        return crear_respuesta(
            evento, "RECHAZAR",
            "La orden de compra no está aprobada.",
            "Aprobación",
            "Solicitar la aprobación de la orden antes de recibir."
        )

    # Regla 3: el proveedor debe estar activo
    if not proveedor or proveedor["status"] != "Active":
        return crear_respuesta(
            evento, "RECHAZAR",
            "El proveedor no se encuentra activo.",
            "Proveedor activo",
            "Revisar el estado del proveedor con compras."
        )

    articulo = evento["payload"]["article_id"]
    cantidad = evento["payload"]["quantity"]

    # Regla 4: el articulo debe pertenecer a la orden
    if articulo not in orden["articulos"]:
        return crear_respuesta(
            evento, "RECHAZAR",
            "El artículo no está registrado en la orden.",
            "Verificación de artículos",
            "Revisar el artículo recibido contra la orden."
        )

    # Regla 5: la cantidad debe ser mayor a cero
    if cantidad <= 0:
        return crear_respuesta(
            evento, "RECHAZAR",
            "La cantidad debe ser mayor a cero.",
            "Validación de cantidades",
            "Capturar una cantidad válida."
        )

    pendiente = orden["articulos"][articulo]["pendiente"]
    tolerancia = orden["articulos"][articulo]["tolerancia"]

    # Regla 6: la cantidad no debe superar pendiente + tolerancia
    if cantidad > pendiente + tolerancia:
        return crear_respuesta(
            evento, "SOLICITAR_AUTORIZACION",
            "La cantidad recibida supera el límite permitido.",
            "Exceso de productos",
            "Solicitar autorización a un responsable."
        )

    return crear_respuesta(
        evento, "CONTINUAR",
        "Recepción validada correctamente.",
        "Ninguna",
        "Continuar con el ingreso al inventario."
    )


# ---------------------------------------------------------------
# 2. CONEXION A NEO4J Y LECTURA DE CONSULTAS CYPHER
# ---------------------------------------------------------------

def conectar():
    host = os.environ.get("NEO4J_HOST", "localhost")
    puerto = os.environ.get("NEO4J_PORT", "7687")
    usuario = os.environ.get("NEO4J_USER", "neo4j")
    clave = os.environ.get("NEO4J_PASSWORD", "password")
    uri = "bolt://" + host + ":" + puerto
    return GraphDatabase.driver(uri, auth=(usuario, clave))


def leer_seccion(nombre):
    # Devuelve el texto Cypher de una seccion de consultas.cypher
    archivo = open(RUTA_CYPHER, encoding="utf-8")
    lineas = archivo.readlines()
    archivo.close()

    texto = ""
    dentro = False
    for linea in lineas:
        if linea.startswith("// SECCION:"):
            dentro = linea.strip() == "// SECCION: " + nombre
        elif dentro and not linea.strip().startswith("//"):
            texto = texto + linea
    return texto.strip()


def esperar_neo4j():
    intentos = 30
    for intento in range(1, intentos + 1):
        try:
            driver = conectar()
            driver.verify_connectivity()
            driver.close()
            print("Neo4j listo en el intento", intento)
            return
        except Exception:
            print("Intento", intento, "de", intentos, "- Neo4j aún no responde")
            time.sleep(5)
    print("Neo4j no respondió a tiempo")
    sys.exit(1)


def cargar_grafo():
    texto = leer_seccion("DATOS")
    partes = texto.split(";")

    driver = conectar()
    with driver.session() as sesion:
        sesion.run("MATCH (n) DETACH DELETE n")
        for parte in partes:
            sentencia = parte.strip()
            if sentencia != "":
                sesion.run(sentencia)
        filas = sesion.run("MATCH (n) RETURN count(n) AS nodos").data()
        print("Grafo cargado. Nodos creados:", filas[0]["nodos"])
    driver.close()


# ---------------------------------------------------------------
# 3. AGENTE CONECTADO AL GRAFO
# ---------------------------------------------------------------

def obtener_datos_orden(driver, orden_id):
    consulta_orden = leer_seccion("CONSULTA_ORDEN")
    consulta_articulos = leer_seccion("CONSULTA_ARTICULOS")

    with driver.session() as sesion:
        filas = sesion.run(consulta_orden, orden_id=orden_id).data()

        if len(filas) == 0:
            return None, None

        fila = filas[0]
        orden = {
            "id": fila["orden"],
            "status": fila["estado_orden"],
            "articulos": {}
        }

        proveedor = None
        if fila["proveedor"] is not None:
            proveedor = {
                "id": fila["proveedor"],
                "status": fila["estado_proveedor"]
            }

        filas_articulos = sesion.run(consulta_articulos, orden_id=orden_id).data()
        for fila_articulo in filas_articulos:
            pendiente = fila_articulo["solicitada"] - fila_articulo["recibida"]
            orden["articulos"][fila_articulo["articulo"]] = {
                "pendiente": pendiente,
                "tolerancia": fila_articulo["tolerancia"]
            }

    return orden, proveedor


def validar_recepcion_neo4j(driver, evento):
    orden_id = evento["payload"]["order_id"]
    orden, proveedor = obtener_datos_orden(driver, orden_id)
    return validar_recepcion(evento, orden, proveedor)


def crear_evento(orden_id, articulo, cantidad):
    evento = {
        "id_mensaje": "MSG",
        "payload": {
            "order_id": orden_id,
            "article_id": articulo,
            "quantity": cantidad
        }
    }
    return evento


def ejecutar_demo():
    cantidad_workflow = int(os.environ.get("CANTIDAD_RECIBIDA", "103"))
    driver = conectar()

    casos = [
        ["Cantidad del workflow (OC-001, A001)", "OC-001", "A001", cantidad_workflow],
        ["Orden no aprobada (OC-002)", "OC-002", "A001", 100],
        ["Proveedor inactivo (OC-003)", "OC-003", "A001", 100],
        ["Orden inexistente (OC-999)", "OC-999", "A001", 100],
        ["Artículo ajeno a la orden (A999 en OC-001)", "OC-001", "A999", 10]
    ]

    print("=== Agente de validación de recepción de compras ===")
    print("Autor: David Torres Almendarez - Matrícula 185393")
    print()

    numero = 1
    for caso in casos:
        evento = crear_evento(caso[1], caso[2], caso[3])
        evento["id_mensaje"] = "MSG-" + str(numero)
        respuesta = validar_recepcion_neo4j(driver, evento)
        print("Caso", numero, "-", caso[0])
        print("   Decisión:", respuesta["decision"])
        print("   Mensaje:", respuesta["mensaje"])
        print("   Regla:", respuesta["regla"])
        print("   Acción sugerida:", respuesta["accion_sugerida"])
        print()
        numero = numero + 1

    driver.close()


# ---------------------------------------------------------------
# 4. PRUEBAS (pytest)
# ---------------------------------------------------------------

def crear_orden_prueba(estado):
    orden = {
        "id": "OC-X",
        "status": estado,
        "articulos": {"A001": {"pendiente": 100, "tolerancia": 5}}
    }
    return orden


def ejecutar_en_grafo(orden_id, articulo, cantidad):
    driver = conectar()
    evento = crear_evento(orden_id, articulo, cantidad)
    respuesta = validar_recepcion_neo4j(driver, evento)
    driver.close()
    return respuesta


# --- Pruebas sin base de datos ---

def test_sin_bd_cantidad_dentro_de_tolerancia():
    evento = crear_evento("OC-X", "A001", 103)
    r = validar_recepcion(evento, crear_orden_prueba("Approved"), {"status": "Active"})
    assert r["decision"] == "CONTINUAR"


def test_sin_bd_cantidad_supera_tolerancia():
    evento = crear_evento("OC-X", "A001", 110)
    r = validar_recepcion(evento, crear_orden_prueba("Approved"), {"status": "Active"})
    assert r["decision"] == "SOLICITAR_AUTORIZACION"


def test_sin_bd_orden_no_aprobada():
    evento = crear_evento("OC-X", "A001", 100)
    r = validar_recepcion(evento, crear_orden_prueba("Pending"), {"status": "Active"})
    assert r["decision"] == "RECHAZAR"


def test_sin_bd_orden_inexistente():
    evento = crear_evento("OC-X", "A001", 100)
    r = validar_recepcion(evento, None, {"status": "Active"})
    assert r["decision"] == "RECHAZAR"


def test_sin_bd_proveedor_inactivo():
    evento = crear_evento("OC-X", "A001", 100)
    r = validar_recepcion(evento, crear_orden_prueba("Approved"), {"status": "Inactive"})
    assert r["decision"] == "RECHAZAR"


def test_sin_bd_articulo_ajeno():
    evento = crear_evento("OC-X", "A999", 10)
    r = validar_recepcion(evento, crear_orden_prueba("Approved"), {"status": "Active"})
    assert r["decision"] == "RECHAZAR"


def test_sin_bd_cantidad_cero():
    evento = crear_evento("OC-X", "A001", 0)
    r = validar_recepcion(evento, crear_orden_prueba("Approved"), {"status": "Active"})
    assert r["decision"] == "RECHAZAR"


# --- Pruebas contra Neo4j (el grafo debe estar cargado) ---

def test_grafo_cantidad_dentro_de_tolerancia():
    assert ejecutar_en_grafo("OC-001", "A001", 103)["decision"] == "CONTINUAR"


def test_grafo_cantidad_supera_tolerancia():
    assert ejecutar_en_grafo("OC-001", "A001", 110)["decision"] == "SOLICITAR_AUTORIZACION"


def test_grafo_orden_no_aprobada():
    assert ejecutar_en_grafo("OC-002", "A001", 100)["decision"] == "RECHAZAR"


def test_grafo_proveedor_inactivo():
    assert ejecutar_en_grafo("OC-003", "A001", 100)["decision"] == "RECHAZAR"


def test_grafo_orden_inexistente():
    assert ejecutar_en_grafo("OC-999", "A001", 100)["decision"] == "RECHAZAR"


def test_grafo_recepcion_parcial_dentro_del_limite():
    # A002: solicitados 50, recibidos 20, pendientes 30, tolerancia 2 -> limite 32
    assert ejecutar_en_grafo("OC-001", "A002", 32)["decision"] == "CONTINUAR"


def test_grafo_recepcion_parcial_excede_el_limite():
    assert ejecutar_en_grafo("OC-001", "A002", 33)["decision"] == "SOLICITAR_AUTORIZACION"


# ---------------------------------------------------------------
# 5. PUNTO DE ENTRADA
# ---------------------------------------------------------------

if __name__ == "__main__":
    comando = "demo"
    if len(sys.argv) > 1:
        comando = sys.argv[1]

    if comando == "esperar":
        esperar_neo4j()
    elif comando == "cargar":
        cargar_grafo()
    elif comando == "demo":
        ejecutar_demo()
    else:
        print("Uso: python agente_recepcion.py esperar | cargar | demo")
        sys.exit(1)
