"""Valores limite: el valor justo en la frontera y el inmediato del otro lado."""
from datetime import date, datetime, timedelta

import pytest

from gabinetes_bajio.excepciones import (CapacidadAlmacenError, ReglaNegocioError,
                                         StockInsuficienteError, ValidacionError)
from gabinetes_bajio.planificacion import cronograma, tiempo_estimado

pytestmark = pytest.mark.tecnica("valores_limite")

LLEGADA = datetime(2026, 12, 2, 8, 0)


# ---------- inventario: MP-001 tiene 600 kg y stock minimo de 200 kg ----------

@pytest.mark.regla("RN-02")
@pytest.mark.parametrize("retiro, queda", [(400, 200), (399.999, 200.001)],
                         ids=["queda justo en el minimo", "queda un poco arriba"])
def test_retiro_hasta_el_stock_minimo(sistema, retiro, queda):
    assert sistema.inventario.retirar("MP-001", retiro)["stock_actual"] == pytest.approx(queda)


@pytest.mark.regla("RN-02")
def test_retiro_que_baja_del_minimo(sistema, stock):
    antes = stock()
    with pytest.raises(StockInsuficienteError):
        sistema.inventario.retirar("MP-001", 400.001)
    assert stock() == antes


@pytest.mark.regla("RN-02")
@pytest.mark.parametrize("retiro, valido", [(0.001, True), (0, False), (-0.001, False)],
                         ids=["minimo positivo", "cero", "apenas negativo"])
def test_retiro_alrededor_de_cero(sistema, retiro, valido):
    if valido:
        sistema.inventario.retirar("MP-001", retiro)
    else:
        with pytest.raises(ValidacionError):
            sistema.inventario.retirar("MP-001", retiro)


@pytest.mark.regla("VAL")
def test_stock_no_negativo(sistema):
    sistema.inventario.actualizar("MP-001", stock_actual=0)
    with pytest.raises(ValidacionError):
        sistema.inventario.actualizar("MP-001", stock_actual=-0.001)


# ---------- evaluacion de solicitudes: el inventario alcanza para N gabinetes ----------

@pytest.mark.regla("RN-03", "RN-06")
def test_solicitud_justo_en_lo_que_alcanza(op, nueva_solicitud, maximo_fabricable):
    assert op.evaluar_solicitud(nueva_solicitud(maximo_fabricable()))["estado"] == "aprobada"


@pytest.mark.regla("RN-03", "RN-06")
def test_solicitud_un_gabinete_arriba(op, nueva_solicitud, maximo_fabricable):
    assert op.evaluar_solicitud(nueva_solicitud(maximo_fabricable() + 1))["estado"] == "pendiente"


@pytest.mark.regla("VAL")
@pytest.mark.parametrize("cantidad, valido", [(1, True), (0, False)], ids=["1 gabinete", "0 gabinetes"])
def test_cantidad_de_la_solicitud(sistema, nueva_solicitud, cantidad, valido):
    if valido:
        nueva_solicitud(cantidad)
    else:
        with pytest.raises(ValidacionError):
            nueva_solicitud(cantidad)


@pytest.mark.regla("VAL")
@pytest.mark.parametrize("dias, valido", [(0, True), (-1, False)],
                         ids=["entrega el mismo dia", "entrega un dia antes"])
def test_fecha_de_entrega(nueva_solicitud, dias, valido):
    recibida = date(2026, 12, 1)
    datos = dict(fecha_recibida=recibida, fecha_entrega=recibida + timedelta(days=dias))
    if valido:
        nueva_solicitud(1, **datos)
    else:
        with pytest.raises(ValidacionError):
            nueva_solicitud(1, **datos)


@pytest.mark.regla("VAL")
@pytest.mark.parametrize("cantidad, valido", [(0.001, True), (0.0009, False)],
                         ids=["minimo permitido", "debajo del minimo"])
def test_cantidad_por_gabinete(sistema, cantidad, valido):
    sistema.inventario.crear(id_material="MP-005", descripcion="Bisagra", stock_actual=10,
                             stock_minimo=1, unidad_medida="piezas")
    if valido:
        sistema.lista_materiales.crear(id_material="MP-005", cantidad_por_gabinete=cantidad)
    else:
        with pytest.raises(ValidacionError):
            sistema.lista_materiales.crear(id_material="MP-005", cantidad_por_gabinete=cantidad)


# ---------- almacenes: ALMC-01 tiene capacidad 50 y ALMC-02 capacidad 200 ----------

@pytest.mark.regla("RN-09")
@pytest.mark.parametrize("ocupacion, valido", [(50, True), (51, False), (0, True), (-1, False)],
                         ids=["lleno", "uno de mas", "vacio", "negativo"])
def test_ocupacion_del_almacen(sistema, ocupacion, valido):
    if valido:
        sistema.almacenes.actualizar("ALMC-01", ocupacion_actual=ocupacion)
    else:
        with pytest.raises((CapacidadAlmacenError, ValidacionError)):
            sistema.almacenes.actualizar("ALMC-01", ocupacion_actual=ocupacion)


@pytest.mark.regla("VAL")
@pytest.mark.parametrize("capacidad, valido", [(1, True), (0, False)], ids=["capacidad 1", "capacidad 0"])
def test_capacidad_minima(sistema, capacidad, valido):
    if valido:
        sistema.almacenes.crear(capacidad=capacidad, ocupacion_actual=0)
    else:
        with pytest.raises(ValidacionError):
            sistema.almacenes.crear(capacidad=capacidad, ocupacion_actual=0)


@pytest.mark.regla("RN-09")
@pytest.mark.parametrize("cantidad, almacen", [(50, "ALMC-01"), (51, "ALMC-02"), (200, "ALMC-02")],
                         ids=["llena ALMC-01", "no cabe en ALMC-01", "llena ALMC-02"])
def test_eleccion_de_almacen(op, cantidad, almacen):
    assert op.elegir_almacen(cantidad) == almacen


@pytest.mark.regla("RN-09")
def test_ningun_almacen_tiene_espacio(op):
    with pytest.raises(CapacidadAlmacenError):
        op.elegir_almacen(201)


@pytest.mark.regla("RN-09")
def test_reserva_de_la_orden_en_curso(op, orden_liberada):
    orden_liberada(20)
    assert op.capacidad_disponible("ALMC-01") == 30


# ---------- registro de produccion ----------

def _registro(sistema, gabinete, inicio=None, fin=None):
    return sistema.registros.crear(id_gabinete=gabinete, id_estacion="EST-01",
                                   fecha_hora_llegada=LLEGADA, fecha_hora_inicio=inicio,
                                   fecha_hora_fin=fin)


@pytest.mark.regla("RN-13")
def test_inicio_igual_a_la_llegada(sistema, orden_liberada):
    gabinete = orden_liberada(1)["gabinetes"][0]
    assert _registro(sistema, gabinete, inicio=LLEGADA)["tiempo_espera"] == 0


@pytest.mark.regla("RN-13")
def test_inicio_antes_de_la_llegada(sistema, orden_liberada):
    gabinete = orden_liberada(1)["gabinetes"][0]
    with pytest.raises(ValidacionError):
        _registro(sistema, gabinete, inicio=LLEGADA - timedelta(seconds=1))


@pytest.mark.regla("RN-13")
def test_fin_igual_al_inicio(sistema, orden_liberada):
    gabinete = orden_liberada(1)["gabinetes"][0]
    assert _registro(sistema, gabinete, inicio=LLEGADA, fin=LLEGADA)["tiempo_real"] == 0


@pytest.mark.regla("RN-13")
def test_fin_antes_del_inicio(sistema, orden_liberada):
    gabinete = orden_liberada(1)["gabinetes"][0]
    with pytest.raises(ValidacionError):
        _registro(sistema, gabinete, inicio=LLEGADA, fin=LLEGADA - timedelta(seconds=1))


# ---------- linea de ensamblaje ----------

@pytest.mark.regla("RN-08")
def test_datos_de_la_linea_del_caso(sistema):
    tiempos = [e["tiempo_estandar"] + e["tiempo_inspeccion"] for e in sistema.estaciones.listar()]
    assert (len(tiempos), sum(tiempos), max(tiempos)) == (6, 58, 14)


@pytest.mark.regla("RN-08")
@pytest.mark.parametrize("n, minutos", [(1, 58), (2, 72)], ids=["1 gabinete", "2 gabinetes"])
def test_tiempo_estimado_en_el_limite_inferior(sistema, n, minutos):
    assert tiempo_estimado(sistema.estaciones.listar(), n) == minutos


@pytest.mark.regla("RN-08")
def test_tiempo_estimado_con_cero_gabinetes(sistema):
    with pytest.raises(ReglaNegocioError):
        tiempo_estimado(sistema.estaciones.listar(), 0)


@pytest.mark.regla("RN-08")
def test_tiempo_estimado_sin_estaciones(sistema_vacio):
    with pytest.raises(ReglaNegocioError):
        tiempo_estimado(sistema_vacio.estaciones.listar(), 1)


@pytest.mark.regla("RN-08")
def test_cronograma_de_un_gabinete(sistema):
    fines = [fin for _, fin in cronograma(sistema.estaciones.listar(), 1)[0]]
    assert fines == [8, 18, 32, 44, 55, 58]
