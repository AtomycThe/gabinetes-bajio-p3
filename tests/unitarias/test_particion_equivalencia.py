"""Particion de equivalencia: un caso por clase valida e invalida de cada tipo de dato."""
import math
from datetime import date, datetime

import pytest

from gabinetes_bajio.base_datos import convertir
from gabinetes_bajio.esquemas import Campo
from gabinetes_bajio.excepciones import (IntegridadReferencialError, RegistroDuplicadoError,
                                         RegistroNoEncontradoError, ValidacionError)

pytestmark = pytest.mark.tecnica("particion_equivalencia")

CLASES_VALIDAS = [
    ("int nativo", Campo("x", "int"), 7, 7),
    ("int como texto", Campo("x", "int"), "7", 7),
    ("int como float entero", Campo("x", "int"), 7.0, 7),
    ("float nativo", Campo("x", "float"), 2.5, 2.5),
    ("float como texto con espacios", Campo("x", "float"), " 2.5 ", 2.5),
    ("float desde int", Campo("x", "float"), 3, 3.0),
    ("date ISO", Campo("x", "date"), "2026-12-08", date(2026, 12, 8)),
    ("date desde datetime", Campo("x", "date"), datetime(2026, 12, 8, 10), date(2026, 12, 8)),
    ("datetime ISO", Campo("x", "datetime"), "2026-12-08T10:30:00", datetime(2026, 12, 8, 10, 30)),
    ("texto con espacios", Campo("x"), "  Celaya ", "Celaya"),
    ("dentro del catalogo", Campo("x", valores=("a", "b")), "a", "a"),
    ("opcional vacio", Campo("x", obligatorio=False), "", None),
    ("opcional None", Campo("x", "float", obligatorio=False), None, None),
]

CLASES_INVALIDAS = [
    ("obligatorio vacio", Campo("x"), ""),
    ("obligatorio solo espacios", Campo("x"), "   "),
    ("obligatorio None", Campo("x", "int"), None),
    ("int con decimales", Campo("x", "int"), 1.5),
    ("int texto no numerico", Campo("x", "int"), "siete"),
    ("int texto decimal", Campo("x", "int"), "1.5"),
    ("int booleano", Campo("x", "int"), True),
    ("float booleano", Campo("x", "float"), False),
    ("float texto no numerico", Campo("x", "float"), "dos"),
    ("float infinito", Campo("x", "float"), math.inf),
    ("float NaN", Campo("x", "float"), math.nan),
    ("float infinito como texto", Campo("x", "float"), "inf"),
    ("date mes 13", Campo("x", "date"), "2026-13-01"),
    ("date formato dd/mm/aaaa", Campo("x", "date"), "08/12/2026"),
    ("datetime no reconocible", Campo("x", "datetime"), "ayer"),
    ("fuera del catalogo", Campo("x", valores=("a", "b")), "c"),
    ("debajo del minimo", Campo("x", "float", minimo=0), -0.5),
]


@pytest.mark.regla("VAL")
@pytest.mark.parametrize("campo, valor, esperado",
                         [c[1:] for c in CLASES_VALIDAS], ids=[c[0] for c in CLASES_VALIDAS])
def test_clase_valida(campo, valor, esperado):
    assert convertir(campo, valor) == esperado


@pytest.mark.regla("VAL")
@pytest.mark.parametrize("campo, valor",
                         [c[1:] for c in CLASES_INVALIDAS], ids=[c[0] for c in CLASES_INVALIDAS])
def test_clase_invalida(campo, valor):
    with pytest.raises(ValidacionError):
        convertir(campo, valor)


# ---------- cantidad de un retiro de inventario ----------

@pytest.mark.regla("RN-02")
@pytest.mark.parametrize("cantidad, queda", [(10, 590), (2.5, 597.5), ("10", 590)],
                         ids=["entero", "decimal", "texto numerico"])
def test_retiro_cantidad_valida(sistema, cantidad, queda):
    assert sistema.inventario.retirar("MP-001", cantidad)["stock_actual"] == queda


@pytest.mark.regla("RN-02")
@pytest.mark.parametrize("cantidad", [0, -5, "diez", None, True, math.inf, math.nan],
                         ids=["cero", "negativo", "texto", "None", "booleano", "infinito", "NaN"])
def test_retiro_cantidad_invalida(sistema, stock, cantidad):
    antes = stock()
    with pytest.raises(ValidacionError):
        sistema.inventario.retirar("MP-001", cantidad)
    assert stock() == antes


@pytest.mark.regla("VAL")
@pytest.mark.parametrize("cantidad", [0, -1, "diez", None, math.inf],
                         ids=["cero", "negativo", "texto", "None", "infinito"])
def test_ingreso_cantidad_invalida(sistema, stock, cantidad):
    antes = stock()
    with pytest.raises(ValidacionError):
        sistema.inventario.ingresar("MP-001", cantidad)
    assert stock() == antes


@pytest.mark.regla("VAL")
@pytest.mark.parametrize("valor", [math.inf, math.nan, True], ids=["infinito", "NaN", "booleano"])
def test_valor_invalido_no_corrompe_el_sistema(sistema, valor):
    """Un dato rechazado no debe quedar en memoria ni impedir guardar despues."""
    with pytest.raises(ValidacionError):
        sistema.inventario.actualizar("MP-001", stock_actual=valor)
    assert sistema.inventario.obtener("MP-001")["stock_actual"] == 600
    sistema.inventario.actualizar("MP-002", stock_actual=11000)


# ---------- identificadores en el CRUD ----------

@pytest.mark.regla("PK")
def test_obtener_id_inexistente(sistema):
    with pytest.raises(RegistroNoEncontradoError):
        sistema.clientes.obtener("CLI-999")


@pytest.mark.regla("PK")
def test_eliminar_id_inexistente(sistema):
    with pytest.raises(RegistroNoEncontradoError):
        sistema.clientes.eliminar("CLI-999")


@pytest.mark.regla("PK")
def test_llave_primaria_duplicada(sistema):
    with pytest.raises(RegistroDuplicadoError):
        sistema.clientes.crear(id_cliente="CLI-001", nombre="X", ciudad="Y", telefono="1")


@pytest.mark.regla("PK")
def test_llave_primaria_no_se_modifica(sistema):
    with pytest.raises(ValidacionError):
        sistema.clientes.actualizar("CLI-001", id_cliente="CLI-050")


@pytest.mark.regla("RN-01")
def test_llave_foranea_inexistente(sistema):
    with pytest.raises(IntegridadReferencialError):
        sistema.solicitudes.crear(cantidad=1, fecha_recibida=date(2026, 12, 1),
                                  fecha_entrega=date(2026, 12, 2), ruta_solicitada="Leon",
                                  id_cliente="CLI-404")


@pytest.mark.regla("RN-01")
def test_no_se_elimina_un_registro_referenciado(sistema, nueva_solicitud):
    nueva_solicitud()
    with pytest.raises(IntegridadReferencialError):
        sistema.clientes.eliminar("CLI-001")


@pytest.mark.regla("VAL")
def test_campo_desconocido(sistema):
    with pytest.raises(ValidacionError):
        sistema.clientes.crear(nombre="A", ciudad="B", telefono="1", color="rojo")


@pytest.mark.regla("RN-01", "RN-14")
def test_gabinete_a_estacion_inexistente(sistema, orden_liberada):
    gabinete = orden_liberada(1)["gabinetes"][0]
    sistema.gabinetes.actualizar(gabinete, estado="en_produccion", id_estacion="EST-01")
    with pytest.raises(IntegridadReferencialError):
        sistema.gabinetes.actualizar(gabinete, id_estacion="EST-99")
