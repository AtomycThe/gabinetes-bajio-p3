"""Configuracion comun de pytest.

- Muestra la fecha y hora de ejecucion en el encabezado (evidencia del Anexo B).
- Marca cada prueba con su nivel segun la carpeta donde vive.
- Con la opcion --matriz imprime la matriz de trazabilidad (regla -> casos -> resultado)
  y la guarda en reporte_pruebas/.
"""
import csv
import platform
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import pytest

REGLAS = {
    "RN-02": "El retiro de inventario debe ser mayor que cero (GestorInventario.retirar)",
    "RN-03": "El inventario no queda por debajo del stock minimo (GestorInventario.retirar / faltante)",
    "RN-04": "Transaccion todo o nada (BaseDatos.transaccion)",
    "RN-05": "La orden de compra suma al stock una sola vez (Operaciones.recibir_orden_compra)",
    "RN-06": "La solicitud se aprueba o queda pendiente con ordenes de compra (Operaciones.evaluar_solicitud)",
    "RN-07": "La orden se libera verificando todo antes de descontar (Operaciones.liberar_orden)",
    "RN-08": "Tiempo estimado de la linea T(n) (planificacion.tiempo_estimado)",
    "RN-09": "La ocupacion del almacen no excede su capacidad (GestorAlmacen / capacidad_disponible)",
    "RN-10": "La orden no se completa con gabinetes sin almacenar (GestorOrdenProduccion)",
    "RN-11": "El pedido pasa a en_curso solo con la orden completada (GestorPedido / despachar_pedido)",
    "RN-12": "Solo se permiten las transiciones de estado definidas (estados.TRANSICIONES)",
    "RN-13": "Llegada <= inicio <= fin y calculo de tiempos (GestorRegistroProduccion)",
    "RN-14": "El gabinete avanza a la estacion siguiente solo con inspeccion aprobada (GestorGabinete)",
    "VAL": "Validacion de tipo, obligatoriedad, catalogo y minimo (base_datos.convertir)",
    "INT": "Integridad: llave primaria unica y llaves foraneas existentes (Gestor / BaseDatos)",
    "PER": "Persistencia en CSV (BaseDatos.cargar / guardar)",
    "PI-1": "Punto de integracion 1: pedido -> orden de produccion",
    "PI-2": "Punto de integracion 2: orden -> inventario (todo o nada)",
    "PI-3": "Punto de integracion 3: linea de ensamblaje -> capacidad",
    "PI-4": "Punto de integracion 4: gabinete terminado -> pedido -> ruta",
    "P2-LOTE": "Carga por lote con limpieza de datos (P2)",
}

NIVELES = {"unitarias": "unitaria", "integracion": "integracion", "sistema": "sistema",
           "disenados": "disenado"}

_resultados = {}


def _nivel(item):
    return next((NIVELES[p] for p in item.path.parts if p in NIVELES), "humo")


def pytest_addoption(parser):
    parser.addoption("--matriz", action="store_true",
                     help="imprime la matriz de trazabilidad y la guarda en reporte_pruebas/")


def pytest_report_header(config):
    return [f"Fecha y hora de ejecucion: {datetime.now():%Y-%m-%d %H:%M:%S}",
            f"Python {platform.python_version()} - {platform.system()} {platform.release()}"]


def pytest_collection_modifyitems(config, items):
    for item in items:
        item.add_marker(getattr(pytest.mark, _nivel(item)))
        for marca in item.iter_markers("regla"):
            for regla in marca.args:
                if regla not in REGLAS:
                    raise pytest.UsageError(f"{item.nodeid}: regla desconocida '{regla}'")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    resultado = yield
    reporte = resultado.get_result()
    if reporte.when != "call" and reporte.passed:
        return
    if hasattr(reporte, "wasxfail"):
        estado = "disenado" if reporte.skipped else "xpass"
    elif reporte.passed:
        estado = "paso"
    elif reporte.failed:
        estado = "fallo"
    else:
        estado = "omitida"
    tecnica = item.get_closest_marker("tecnica")
    _resultados.setdefault(item.nodeid, {
        "prueba": item.nodeid, "nivel": _nivel(item),
        "tecnica": tecnica.args[0] if tecnica else "",
        "reglas": sorted({r for m in item.iter_markers("regla") for r in m.args}),
        "resultado": estado})


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    if not config.getoption("--matriz"):
        return
    por_regla = defaultdict(list)
    for r in _resultados.values():
        for regla in r["reglas"]:
            por_regla[regla].append(r)

    tr = terminalreporter
    tr.section("Matriz de trazabilidad")
    tr.write_line(f"{'Regla':8} {'Casos':>5} {'Paso':>5} {'Fallo':>5} {'Disen':>5}  Descripcion")
    filas = []
    for regla, descripcion in REGLAS.items():
        casos = por_regla.get(regla, [])
        conteo = Counter(c["resultado"] for c in casos)
        aviso = "   <-- SIN PRUEBA" if not casos else ""
        tr.write_line(f"{regla:8} {len(casos):5} {conteo['paso']:5} {conteo['fallo']:5} "
                      f"{conteo['disenado']:5}  {descripcion}{aviso}")
        filas.append({"regla": regla, "descripcion": descripcion, "casos": len(casos),
                      "pasaron": conteo["paso"], "fallaron": conteo["fallo"],
                      "disenados": conteo["disenado"],
                      "pruebas": " | ".join(c["prueba"] for c in casos)})

    carpeta = Path(config.rootpath) / "reporte_pruebas"
    carpeta.mkdir(exist_ok=True)
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(carpeta / "matriz_trazabilidad.csv", "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=["fecha", *filas[0]])
        escritor.writeheader()
        escritor.writerows({"fecha": fecha, **fila} for fila in filas)
    with open(carpeta / "resultados.csv", "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=["fecha", "prueba", "nivel", "tecnica", "reglas",
                                                 "resultado"])
        escritor.writeheader()
        for r in _resultados.values():
            escritor.writerow({"fecha": fecha, **r, "reglas": " ".join(r["reglas"])})
    tr.write_line(f"\nGuardado en {carpeta / 'matriz_trazabilidad.csv'} y resultados.csv")
