"""Los cuatro puntos de integracion entre inventario (P1), pedidos (P2) y produccion (P3)."""
from datetime import date, datetime

import pytest

from gabinetes_bajio.excepciones import (ReglaNegocioError, StockInsuficienteError,
                                         TransicionInvalidaError)
from gabinetes_bajio.planificacion import cronograma, tiempo_estimado

pytestmark = pytest.mark.tecnica("caso_de_uso")


def _terminar(sistema, gabinetes):
    for g in gabinetes:
        sistema.gabinetes.actualizar(g, estado="en_produccion")
        sistema.gabinetes.actualizar(g, estado="terminado")


# ---------- 1. Pedido -> orden de produccion ----------

@pytest.mark.regla("PI-1")
def test_la_orden_y_el_pedido_quedan_vinculados(sistema, op, solicitud_aprobada):
    sid = solicitud_aprobada(20)
    res = op.liberar_orden(sid)
    solicitud = sistema.solicitudes.obtener(sid)
    assert res["orden"]["id_solicitud"] == sid
    assert res["pedido"]["id_orden"] == res["orden"]["id_orden"]
    assert res["pedido"]["id_cliente"] == solicitud["id_cliente"]
    assert res["pedido"]["fecha_entrega"] == solicitud["fecha_entrega"]


@pytest.mark.regla("PI-1")
@pytest.mark.parametrize("ruta_solicitada, id_ruta", [("Leon", "RUTA-01"), ("RUTA-02", "RUTA-02")],
                         ids=["por destino", "por id de ruta"])
def test_el_pedido_resuelve_su_ruta(op, solicitud_aprobada, ruta_solicitada, id_ruta):
    res = op.liberar_orden(solicitud_aprobada(5, ruta_solicitada=ruta_solicitada))
    assert res["pedido"]["id_ruta"] == id_ruta


# ---------- 2. Orden -> inventario ----------

@pytest.mark.regla("PI-2", "RN-07")
@pytest.mark.parametrize("n", [1, 20, 66])
def test_se_descuenta_exactamente_la_lista_de_materiales(sistema, op, solicitud_aprobada, stock, n):
    antes = stock()
    op.liberar_orden(solicitud_aprobada(n))
    despues = stock()
    for renglon in sistema.lista_materiales.listar():
        material = renglon["id_material"]
        assert antes[material] - despues[material] == pytest.approx(renglon["cantidad_por_gabinete"] * n)


@pytest.mark.regla("PI-2", "RN-04")
def test_si_un_solo_material_falta_no_se_descuenta_ninguno(sistema, op, solicitud_aprobada, stock):
    sid = solicitud_aprobada(10)
    sistema.inventario.actualizar("MP-004", stock_actual=160)     # alcanza para 3 gabinetes
    antes = stock()
    with pytest.raises(StockInsuficienteError):
        op.liberar_orden(sid)
    assert stock() == antes


@pytest.mark.regla("PI-2", "RN-05")
def test_la_compra_recibida_habilita_la_solicitud(sistema, op, nueva_solicitud):
    sid = nueva_solicitud(100)
    for compra in op.evaluar_solicitud(sid)["ordenes_compra"]:
        op.recibir_orden_compra(compra["id_compra"])
    assert op.reevaluar_pendientes()[sid]["estado"] == "aprobada"
    op.liberar_orden(sid)


@pytest.mark.regla("RN-05")
def test_la_compra_no_se_recibe_dos_veces(sistema, op, nueva_solicitud, stock):
    compra = op.evaluar_solicitud(nueva_solicitud(100))["ordenes_compra"][0]
    op.recibir_orden_compra(compra["id_compra"])
    despues = stock()
    with pytest.raises(TransicionInvalidaError):
        op.recibir_orden_compra(compra["id_compra"])
    assert stock() == despues


# ---------- 3. Linea de ensamblaje -> capacidad ----------

@pytest.mark.regla("PI-3", "RN-08")
@pytest.mark.parametrize("n", [1, 7, 20, 66])
def test_la_orden_lleva_el_tiempo_de_la_linea(sistema, op, solicitud_aprobada, n):
    estaciones = sistema.estaciones.listar()
    tiempos = [e["tiempo_estandar"] + e["tiempo_inspeccion"] for e in estaciones]
    res = op.liberar_orden(solicitud_aprobada(n))
    assert res["orden"]["tiempo_estimado"] == sum(tiempos) + (n - 1) * max(tiempos)


@pytest.mark.regla("PI-3", "RN-08")
@pytest.mark.parametrize("n", range(1, 31))
def test_cronograma_y_formula_coinciden(sistema, n):
    estaciones = sistema.estaciones.listar()
    assert cronograma(estaciones, n)[-1][-1][1] == tiempo_estimado(estaciones, n)


@pytest.mark.regla("PI-3", "RN-08")
def test_el_cuello_de_botella_marca_el_ritmo(sistema):
    """Despues del primer gabinete, sale uno nuevo cada 14 min (Soldadura y Armado)."""
    fines = [g[-1][1] for g in cronograma(sistema.estaciones.listar(), 10)]
    assert {b - a for a, b in zip(fines, fines[1:])} == {14}


# ---------- 4. Gabinete terminado -> pedido -> ruta ----------

@pytest.mark.regla("PI-4", "RN-11")
def test_no_se_despacha_sin_terminar_la_orden(op, orden_liberada):
    res = orden_liberada(2)
    with pytest.raises(ReglaNegocioError):
        op.despachar_pedido(res["pedido"]["id_pedido"])


@pytest.mark.regla("RN-10")
def test_la_orden_no_se_completa_con_gabinetes_sin_almacenar(sistema, orden_liberada):
    res = orden_liberada(2)
    with pytest.raises(ReglaNegocioError):
        sistema.ordenes.actualizar(res["orden"]["id_orden"], estado="completada")
    assert sistema.ordenes.obtener(res["orden"]["id_orden"])["estado"] == "en_produccion"


@pytest.mark.regla("RN-11")
def test_el_pedido_no_cambia_a_en_curso_desde_el_gestor(sistema, orden_liberada):
    res = orden_liberada(2)
    with pytest.raises(ReglaNegocioError):
        sistema.pedidos.actualizar(res["pedido"]["id_pedido"], estado="en_curso")


@pytest.mark.regla("PI-4", "RN-10", "RN-09")
def test_almacenar_completa_la_orden_al_ultimo_gabinete(sistema, op, orden_liberada):
    res = orden_liberada(3)
    _terminar(sistema, res["gabinetes"])
    for i, g in enumerate(res["gabinetes"], start=1):
        assert sistema.ordenes.obtener(res["orden"]["id_orden"])["estado"] == "en_produccion"
        op.almacenar_gabinete(g)
        assert sistema.almacenes.obtener("ALMC-01")["ocupacion_actual"] == i
    orden = sistema.ordenes.obtener(res["orden"]["id_orden"])
    assert orden["estado"] == "completada" and orden["fecha_hora_fin"] is not None


@pytest.mark.regla("PI-4", "RN-12")
def test_no_se_almacena_un_gabinete_sin_terminar(op, orden_liberada):
    gabinete = orden_liberada(1)["gabinetes"][0]
    with pytest.raises(TransicionInvalidaError):
        op.almacenar_gabinete(gabinete)


@pytest.mark.regla("PI-4", "RN-09", "RN-12")
def test_un_gabinete_no_se_almacena_dos_veces(sistema, op, orden_liberada):
    res = orden_liberada(2)
    _terminar(sistema, res["gabinetes"])
    op.almacenar_gabinete(res["gabinetes"][0])
    with pytest.raises(TransicionInvalidaError):
        op.almacenar_gabinete(res["gabinetes"][0])
    assert sistema.almacenes.obtener("ALMC-01")["ocupacion_actual"] == 1


@pytest.mark.regla("PI-4", "RN-11", "RN-09")
def test_ciclo_completo_hasta_la_entrega(sistema, op, orden_liberada):
    res = orden_liberada(3)
    pid = res["pedido"]["id_pedido"]
    _terminar(sistema, res["gabinetes"])
    for g in res["gabinetes"]:
        op.almacenar_gabinete(g)
    pedido = op.despachar_pedido(pid, date(2026, 12, 3))
    assert (pedido["estado"], pedido["fecha_envio"], pedido["id_ruta"]) == ("en_curso", date(2026, 12, 3), "RUTA-01")
    assert sistema.almacenes.obtener("ALMC-01")["ocupacion_actual"] == 0
    assert op.confirmar_entrega(pid)["estado"] == "completado"


@pytest.mark.regla("PI-4", "RN-09", "RN-12")
def test_un_pedido_no_se_despacha_dos_veces(sistema, op, orden_liberada):
    """El segundo despacho no debe volver a restar la ocupacion de otro pedido en el mismo almacen."""
    primero, segundo = orden_liberada(2), orden_liberada(3)
    for res in (primero, segundo):
        _terminar(sistema, res["gabinetes"])
        for g in res["gabinetes"]:
            op.almacenar_gabinete(g)
    op.despachar_pedido(primero["pedido"]["id_pedido"])
    with pytest.raises(TransicionInvalidaError):
        op.despachar_pedido(primero["pedido"]["id_pedido"])
    assert sistema.almacenes.obtener("ALMC-01")["ocupacion_actual"] == 3


@pytest.mark.regla("PI-4", "RN-12")
def test_no_se_confirma_entrega_sin_despachar(op, orden_liberada):
    res = orden_liberada(1)
    with pytest.raises(TransicionInvalidaError):
        op.confirmar_entrega(res["pedido"]["id_pedido"])


@pytest.mark.regla("RN-14")
def test_el_gabinete_avanza_solo_con_inspeccion_aprobada(sistema, orden_liberada):
    g = orden_liberada(1)["gabinetes"][0]
    sistema.gabinetes.actualizar(g, estado="en_produccion", id_estacion="EST-01")
    reg = sistema.registros.crear(id_gabinete=g, id_estacion="EST-01",
                                  fecha_hora_llegada=datetime(2026, 12, 2, 8, 0))["id_registro"]
    with pytest.raises(ReglaNegocioError):
        sistema.gabinetes.actualizar(g, id_estacion="EST-02")
    sistema.inspecciones.crear(id_registro=reg, fecha_hora=datetime(2026, 12, 2, 8, 8),
                               resultado="rechazada", tiempo_real=2)
    with pytest.raises(ReglaNegocioError):
        sistema.gabinetes.actualizar(g, id_estacion="EST-02")
    sistema.inspecciones.crear(id_registro=reg, fecha_hora=datetime(2026, 12, 2, 8, 20),
                               resultado="aprobada", tiempo_real=2)
    with pytest.raises(ReglaNegocioError):
        sistema.gabinetes.actualizar(g, id_estacion="EST-03")          # no salta estaciones
    assert sistema.gabinetes.actualizar(g, id_estacion="EST-02")["id_estacion"] == "EST-02"
