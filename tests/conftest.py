"""Fixtures compartidas: cada prueba recibe un sistema nuevo en una carpeta temporal."""
import copy
from datetime import date, datetime

import pytest

from gabinetes_bajio import Operaciones, Sistema
from gabinetes_bajio.datos_semilla import sembrar_catalogos, sembrar_ejemplo

AHORA = datetime(2026, 12, 2, 8, 0)


@pytest.fixture
def sistema(tmp_path):
    """Sistema con los catalogos del caso y los datos de ejemplo."""
    s = Sistema(tmp_path / "datos")
    sembrar_catalogos(s)
    sembrar_ejemplo(s)
    return s


@pytest.fixture
def sistema_vacio(tmp_path):
    return Sistema(tmp_path / "vacio")


@pytest.fixture
def op(sistema):
    return Operaciones(sistema)


@pytest.fixture
def nueva_solicitud(sistema):
    """Crea una solicitud en_evaluacion y devuelve su id."""
    def crear(cantidad=20, **cambios):
        datos = dict(cantidad=cantidad, fecha_recibida=date(2026, 12, 1),
                     fecha_entrega=date(2026, 12, 15), ruta_solicitada="Leon", id_cliente="CLI-001")
        datos.update(cambios)
        return sistema.solicitudes.crear(**datos)["id_solicitud"]
    return crear


@pytest.fixture
def solicitud_aprobada(op, nueva_solicitud):
    def crear(cantidad=20, **cambios):
        id_solicitud = nueva_solicitud(cantidad, **cambios)
        assert op.evaluar_solicitud(id_solicitud)["estado"] == "aprobada"
        return id_solicitud
    return crear


@pytest.fixture
def orden_liberada(op, solicitud_aprobada):
    """Libera una orden y devuelve {'orden', 'pedido', 'gabinetes'}."""
    def liberar(cantidad=20):
        return op.liberar_orden(solicitud_aprobada(cantidad), ahora=AHORA)
    return liberar


@pytest.fixture
def stock(sistema):
    return lambda: {m["id_material"]: m["stock_actual"] for m in sistema.inventario.listar()}


@pytest.fixture
def foto(sistema):
    """Copia de todas las tablas, para comprobar que una operacion fallida no cambio nada."""
    return lambda: copy.deepcopy(sistema.bd.filas)


@pytest.fixture
def forzar(sistema):
    """Cambia un campo directo en memoria (solo para preparar escenarios de prueba)."""
    def cambiar(entidad, pk, **campos):
        tabla = sistema.bd.tablas[entidad]
        fila = next(f for f in sistema.bd.filas[entidad] if f[tabla.pk] == pk)
        fila.update(campos)
        sistema.bd.guardar(entidad)
    return cambiar


@pytest.fixture
def maximo_fabricable(sistema):
    """Gabinetes que alcanza el inventario actual sin bajar del stock minimo."""
    def calcular():
        inventario = {m["id_material"]: m for m in sistema.inventario.listar()}
        return int(min((inventario[r["id_material"]]["stock_actual"]
                        - inventario[r["id_material"]]["stock_minimo"]) // r["cantidad_por_gabinete"]
                       for r in sistema.lista_materiales.listar()))
    return calcular
