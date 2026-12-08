"""Persistencia: lo que se guarda en los CSV se vuelve a leer igual, y un CSV danado se rechaza."""
import csv

import pytest

from gabinetes_bajio import Sistema
from gabinetes_bajio.esquemas import TABLAS
from gabinetes_bajio.excepciones import (IntegridadReferencialError, RegistroDuplicadoError,
                                         ReglaNegocioError, ValidacionError)

pytestmark = [pytest.mark.tecnica("particion_equivalencia"), pytest.mark.regla("PER")]


def _reescribir(ruta, filas):
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(filas)


def test_existe_un_csv_por_entidad(sistema):
    archivos = {p.name for p in sistema.bd.carpeta.glob("*.csv")}
    assert archivos == {t.archivo for t in TABLAS}


def test_ida_y_vuelta_de_todas_las_tablas(sistema, op, orden_liberada):
    res = orden_liberada(3)
    sistema.gabinetes.actualizar(res["gabinetes"][0], estado="en_produccion", id_estacion="EST-01")
    releido = Sistema(sistema.bd.carpeta)
    assert releido.bd.filas == sistema.bd.filas


@pytest.mark.regla("VAL")
def test_csv_sin_columnas(sistema):
    _reescribir(sistema.bd.carpeta / "clientes.csv", [["id_cliente", "nombre"], ["CLI-001", "X"]])
    with pytest.raises(ValidacionError):
        Sistema(sistema.bd.carpeta)


@pytest.mark.regla("VAL")
def test_csv_con_dato_de_tipo_incorrecto(sistema):
    _reescribir(sistema.bd.carpeta / "almacenes.csv",
                [["id_almacen", "capacidad", "ocupacion_actual"], ["ALMC-01", "abc", "0"]])
    with pytest.raises(ValidacionError):
        Sistema(sistema.bd.carpeta)


@pytest.mark.regla("PK")
def test_csv_con_llave_primaria_repetida(sistema):
    _reescribir(sistema.bd.carpeta / "clientes.csv",
                [["id_cliente", "nombre", "ciudad", "telefono"],
                 ["CLI-001", "A", "Leon", "1"], ["CLI-001", "B", "Celaya", "2"]])
    with pytest.raises(RegistroDuplicadoError):
        Sistema(sistema.bd.carpeta)


@pytest.mark.regla("RN-01")
def test_csv_con_llave_foranea_rota(sistema):
    _reescribir(sistema.bd.carpeta / "solicitudes.csv",
                [["id_solicitud", "cantidad", "fecha_recibida", "fecha_entrega", "estado",
                  "ruta_solicitada", "id_cliente"],
                 ["SOL-0001", "1", "2026-12-01", "2026-12-02", "en_evaluacion", "Leon", "CLI-404"]])
    with pytest.raises(IntegridadReferencialError):
        Sistema(sistema.bd.carpeta)


@pytest.mark.regla("RN-04")
def test_la_transaccion_fallida_restaura_los_csv(sistema, op, solicitud_aprobada):
    sid = solicitud_aprobada(20)
    sistema.solicitudes.actualizar(sid, ruta_solicitada="Atlantida")
    antes = Sistema(sistema.bd.carpeta).bd.filas
    with pytest.raises(ReglaNegocioError):
        op.liberar_orden(sid)
    assert Sistema(sistema.bd.carpeta).bd.filas == antes
