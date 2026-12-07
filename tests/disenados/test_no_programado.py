"""Casos disenados para lo que la guia pide y el sistema todavia no tiene.

Cada prueba esta marcada como xfail(strict=True): hoy falla a proposito y pytest la reporta
como "xfailed". Si alguien programa la funcionalidad y la prueba empieza a pasar, pytest
lo marca como error para que se quite el xfail y la prueba cuente como normal.
"""
import pytest

from gabinetes_bajio.excepciones import ValidacionError
from tests.conftest import AHORA

pytestmark = pytest.mark.tecnica("particion_equivalencia")

NO_PROGRAMADO = "Disenado, no programado"


# ---------- Punto de integracion 1: orden sin pedido (produccion para inventario) ----------

@pytest.mark.regla("PI-1")
@pytest.mark.xfail(strict=True, raises=ValidacionError,
                   reason=NO_PROGRAMADO + ": OrdenProduccion exige id_solicitud")
def test_orden_para_inventario_sin_pedido(sistema):
    orden = sistema.ordenes.crear(cantidad=5, tiempo_estimado=114, fecha_hora_inicio=AHORA,
                                  id_almacen="ALMC-01")
    assert orden["id_solicitud"] is None
    assert sistema.pedidos.listar(id_orden=orden["id_orden"]) == []


# ---------- P2: carga por lote con limpieza de datos ----------

CSV_CLIENTES = (
    "id_cliente,nombre,ciudad,telefono\n"
    "CLI-010,  Ferreteria Norte  , Leon ,4771112233\n"     # valido, con espacios de sobra
    "\n"                                                    # renglon vacio
    "CLI-011,Electro Bajio,Celaya,\n"                       # falta telefono
    "CLI-010,Repetido,Leon,4770000000\n"                    # id repetido en el mismo lote
    "CLI-001,Ya existia,Leon,4770000000\n"                  # id que ya esta en el sistema
    "CLI-012,Industrias Irapuato,Irapuato,4621234567\n"     # valido
)


@pytest.fixture
def lote(tmp_path):
    ruta = tmp_path / "clientes_lote.csv"
    ruta.write_text(CSV_CLIENTES, encoding="utf-8")
    return ruta


@pytest.mark.regla("P2-LOTE")
@pytest.mark.xfail(strict=True, raises=ImportError, reason=NO_PROGRAMADO + ": no existe la carga por lote")
def test_lote_importa_los_validos_y_limpia_espacios(sistema, lote):
    from gabinetes_bajio.carga_lote import cargar_lote
    resultado = cargar_lote(sistema, "Cliente", lote)
    assert [c["id_cliente"] for c in resultado["importados"]] == ["CLI-010", "CLI-012"]
    assert sistema.clientes.obtener("CLI-010")["nombre"] == "Ferreteria Norte"


@pytest.mark.regla("P2-LOTE")
@pytest.mark.xfail(strict=True, raises=ImportError, reason=NO_PROGRAMADO + ": no existe la carga por lote")
def test_lote_reporta_cada_renglon_rechazado_sin_detenerse(sistema, lote):
    from gabinetes_bajio.carga_lote import cargar_lote
    resultado = cargar_lote(sistema, "Cliente", lote)
    rechazados = {r["linea"]: r["motivo"] for r in resultado["rechazados"]}
    assert set(rechazados) == {4, 5, 6}
    assert sistema.clientes.obtener("CLI-001")["nombre"] != "Ya existia"


# ---------- Punto de integracion 3: cuantos gabinetes se pueden prometer ----------

@pytest.mark.regla("PI-3")
@pytest.mark.xfail(strict=True, raises=ImportError, reason=NO_PROGRAMADO + ": no hay calculo de capacidad")
def test_gabinetes_que_caben_en_una_jornada(sistema):
    from gabinetes_bajio.planificacion import gabinetes_en_tiempo
    # Cap. 1.4: jornada de 8 h menos 30 min de descanso = 450 min; T(n) = 58 + 14(n - 1) <= 450  ->  n = 29
    assert gabinetes_en_tiempo(sistema.estaciones.listar(), 450) == 29
    assert gabinetes_en_tiempo(sistema.estaciones.listar(), 57) == 0


@pytest.mark.regla("PI-3")
@pytest.mark.xfail(strict=True, raises=ImportError, reason=NO_PROGRAMADO + ": no hay calculo del cuello real")
def test_cuello_de_botella_real_con_tiempos_medidos(sistema):
    from gabinetes_bajio.planificacion import cuello_real
    # Escenario simulado del Cap. 1.4: promedios reales 9, 11, 15, 17, 12 y 4 min
    promedios = {"EST-01": 9, "EST-02": 11, "EST-03": 15, "EST-04": 17, "EST-05": 12, "EST-06": 4}
    medidos = [{"id_estacion": e, "tiempo_real": t + d} for e, t in promedios.items() for d in (-1, 1)]
    assert cuello_real(medidos) == "EST-04"
