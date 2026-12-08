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
    "RN-01": "Toda llave foranea debe existir y no se borra un registro referenciado (gestor.py)",
    "RN-02": "Un retiro no puede ser <= 0 ni dejar el inventario bajo el stock minimo (GestorInventario.retirar)",
    "RN-03": "Aprobar o liberar exige existencias - requerido >= stock minimo (faltante / faltantes)",
    "RN-04": "Todo o nada: se verifica todo antes de descontar y un fallo revierte todas las tablas",
    "RN-05": "Una orden de compra incrementa el stock una sola vez (recibir_orden_compra)",
    "RN-06": "Solicitud: en_evaluacion -> aprobada o pendiente; pendiente -> en_evaluacion",
    "RN-07": "La orden nace de una solicitud aprobada y cada solicitud genera una sola orden",
    "RN-08": "Tiempo estimado T(n) = 58 + 14(n - 1) (planificacion.tiempo_estimado)",
    "RN-09": "La ocupacion del almacen no excede la capacidad ni es negativa; se descuenta lo reservado",
    "RN-10": "La orden se completa solo cuando todos sus gabinetes estan almacenados",
    "RN-11": "El pedido pasa a en_curso solo con la orden completada y a completado al confirmar la entrega",
    "RN-12": "Solo se permiten las transiciones de la maquina de estados (estados.TRANSICIONES)",
    "RN-13": "Llegada <= inicio <= fin; espera y duracion en minutos (GestorRegistroProduccion)",
    "RN-14": "El gabinete avanza a la estacion siguiente solo con inspeccion aprobada (GestorGabinete)",
    "VAL": "Validacion de tipo, obligatoriedad, catalogo y minimo (base_datos.convertir)",
    "PK": "Llave primaria unica, inmutable y existente al buscar o borrar (gestor.py / BaseDatos)",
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
