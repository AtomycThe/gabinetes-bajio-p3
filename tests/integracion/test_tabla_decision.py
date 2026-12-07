"""Tablas de decision de las dos operaciones con mas condiciones.

Liberar orden (Operaciones.liberar_orden)
| Regla | Aprobada | Sin orden previa | Stock alcanza | Almacen con espacio | Ruta existe | Resultado              |
|-------|----------|------------------|---------------|---------------------|-------------|------------------------|
| R1    | No       | -                | -             | -                   | -           | ReglaNegocioError      |
| R2    | Si       | No               | -             | -                   | -           | ReglaNegocioError      |
| R3    | Si       | Si               | No            | -                   | -           | StockInsuficienteError |
| R4    | Si       | Si               | Si            | No                  | -           | CapacidadAlmacenError  |
| R5    | Si       | Si               | Si            | Si                  | No          | ReglaNegocioError      |
| R6    | Si       | Si               | Si            | Si                  | Si          | Orden + pedido + gabinetes |
En R1-R5 ninguna tabla cambia, ni en memoria ni en los CSV.
"""
import pytest

from gabinetes_bajio import Sistema
from gabinetes_bajio.excepciones import (CapacidadAlmacenError, ReglaNegocioError,
                                         StockInsuficienteError, TransicionInvalidaError)

pytestmark = pytest.mark.tecnica("tabla_decision")


def _no_aprobada(ctx):
    return ctx["nueva_solicitud"](20)


def _ya_liberada(ctx):
    sid = ctx["solicitud_aprobada"](20)
    ctx["op"].liberar_orden(sid)
    return sid


def _sin_stock(ctx):
    sid = ctx["solicitud_aprobada"](20)
    ctx["sistema"].inventario.actualizar("MP-003", stock_actual=105)   # 20 gabinetes piden 10 L
    return sid


def _almacenes_llenos(ctx):
    sid = ctx["solicitud_aprobada"](20)
    ctx["sistema"].almacenes.actualizar("ALMC-01", ocupacion_actual=50)
    ctx["sistema"].almacenes.actualizar("ALMC-02", ocupacion_actual=200)
    return sid


def _sin_ruta(ctx):
    sid = ctx["solicitud_aprobada"](20)
    ctx["sistema"].solicitudes.actualizar(sid, ruta_solicitada="Atlantida")
    return sid


CASOS_FALLIDOS = [
    ("R1 solicitud no aprobada", _no_aprobada, ReglaNegocioError, ("RN-07",)),
    ("R2 ya tiene orden", _ya_liberada, ReglaNegocioError, ("RN-07",)),
    ("R3 stock insuficiente", _sin_stock, StockInsuficienteError, ("RN-03", "RN-04", "PI-2")),
    ("R4 almacenes llenos", _almacenes_llenos, CapacidadAlmacenError, ("RN-09", "RN-04")),
    ("R5 ruta inexistente", _sin_ruta, ReglaNegocioError, ("RN-04", "PI-1")),
]


@pytest.fixture
def ctx(sistema, op, nueva_solicitud, solicitud_aprobada):
    return dict(sistema=sistema, op=op, nueva_solicitud=nueva_solicitud,
                solicitud_aprobada=solicitud_aprobada)


@pytest.mark.parametrize(
    "preparar, error",
    [pytest.param(p, e, marks=pytest.mark.regla(*r), id=n) for n, p, e, r in CASOS_FALLIDOS])
def test_liberacion_rechazada_no_cambia_nada(ctx, foto, preparar, error):
    sid = preparar(ctx)
    antes = foto()
    with pytest.raises(error):
        ctx["op"].liberar_orden(sid)
    assert ctx["sistema"].bd.filas == antes
    assert Sistema(ctx["sistema"].bd.carpeta).bd.filas == antes      # tambien en los CSV


@pytest.mark.regla("RN-07", "PI-1", "PI-2")
def test_r6_liberacion_exitosa(sistema, op, solicitud_aprobada):
    res = op.liberar_orden(solicitud_aprobada(20))
    assert res["orden"]["estado"] == "en_produccion"
    assert res["pedido"]["estado"] == "pendiente"
    assert len(res["gabinetes"]) == 20


# ---------- evaluar solicitud (Operaciones.evaluar_solicitud) ----------
# | Estado en_evaluacion | Faltan materiales | Ya hay compra en camino | Resultado                     |
# | No                   | -                 | -                       | TransicionInvalidaError       |
# | Si                   | No                | -                       | aprobada, sin compras         |
# | Si                   | Si                | No                      | pendiente, compra el faltante |
# | Si                   | Si                | Si (cubre el faltante)  | pendiente, sin compra nueva   |

@pytest.mark.regla("RN-06", "RN-12")
def test_evaluar_solicitud_que_no_esta_en_evaluacion(op, solicitud_aprobada):
    with pytest.raises(TransicionInvalidaError):
        op.evaluar_solicitud(solicitud_aprobada(1))


@pytest.mark.regla("RN-06")
def test_evaluar_con_stock_suficiente(op, nueva_solicitud):
    assert op.evaluar_solicitud(nueva_solicitud(20)) == {
        "estado": "aprobada", "faltantes": {}, "ordenes_compra": []}


@pytest.mark.regla("RN-06", "RN-03")
def test_evaluar_sin_stock_genera_compra(op, nueva_solicitud):
    r = op.evaluar_solicitud(nueva_solicitud(100))        # MP-001: 400 kg libres, se piden 600
    assert r["estado"] == "pendiente"
    compras = {c["id_material"]: c["cantidad"] for c in r["ordenes_compra"]}
    assert compras == r["faltantes"]
    assert compras["MP-001"] == 200


@pytest.mark.regla("RN-06")
def test_evaluar_con_compra_en_camino_no_duplica(sistema, op, nueva_solicitud):
    op.evaluar_solicitud(nueva_solicitud(100))
    r = op.evaluar_solicitud(nueva_solicitud(100))
    assert r["estado"] == "pendiente"
    assert r["ordenes_compra"] == []
    assert len(sistema.ordenes_compra.listar(id_material="MP-001")) == 1
