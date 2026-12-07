"""Transicion de estados: se prueban TODOS los pares (origen, destino) de cada maquina de estados.

PERMITIDAS es el oraculo de la prueba: se escribe aparte del codigo (estados.py) y debe
coincidir con los diagramas de estado de la documentacion.
"""
import pytest

from gabinetes_bajio import esquemas
from gabinetes_bajio.excepciones import TransicionInvalidaError

pytestmark = [pytest.mark.tecnica("transicion_estados"), pytest.mark.regla("RN-12")]

PERMITIDAS = {
    "Solicitud": {("en_evaluacion", "aprobada"), ("en_evaluacion", "pendiente"),
                  ("pendiente", "en_evaluacion")},
    "OrdenCompra": {("pedido", "recibido")},
    "OrdenProduccion": {("en_produccion", "completada")},
    "Pedido": {("pendiente", "en_curso"), ("en_curso", "completado")},
    "Gabinete": {("pendiente", "en_produccion"), ("pendiente", "en_espera"), ("en_produccion", "en_espera"),
                 ("en_espera", "en_produccion"), ("en_produccion", "terminado"),
                 ("terminado", "almacenado")},
    "EstacionProduccion": {("disponible", "ocupada"), ("ocupada", "disponible")},
}

ESTADOS = {
    "Solicitud": esquemas.ESTADOS_SOLICITUD,
    "OrdenCompra": esquemas.ESTADOS_COMPRA,
    "OrdenProduccion": esquemas.ESTADOS_ORDEN,
    "Pedido": esquemas.ESTADOS_PEDIDO,
    "Gabinete": esquemas.ESTADOS_GABINETE,
    "EstacionProduccion": esquemas.ESTADOS_ESTACION,
}

INICIAL = {"Solicitud": "en_evaluacion", "OrdenCompra": "pedido", "OrdenProduccion": "en_produccion",
           "Pedido": "pendiente", "Gabinete": "pendiente", "EstacionProduccion": "disponible"}

PARES = [(entidad, origen, destino)
         for entidad, estados in ESTADOS.items()
         for origen in estados for destino in estados if origen != destino]


@pytest.fixture
def registro(sistema, op, orden_liberada, nueva_solicitud, forzar):
    """Devuelve (gestor, id) de un registro de la entidad, con las precondiciones de sus guardas."""
    def preparar(entidad):
        if entidad == "Solicitud":
            return sistema.solicitudes, nueva_solicitud(5)
        if entidad == "OrdenCompra":
            compra = op.evaluar_solicitud(nueva_solicitud(100))["ordenes_compra"][0]
            return sistema.ordenes_compra, compra["id_compra"]
        if entidad == "EstacionProduccion":
            return sistema.estaciones, "EST-01"
        res = orden_liberada(1)
        if entidad == "Gabinete":
            return sistema.gabinetes, res["gabinetes"][0]
        if entidad == "OrdenProduccion":      # RN-10: sus gabinetes ya estan almacenados
            forzar("Gabinete", res["gabinetes"][0], estado="almacenado")
            return sistema.ordenes, res["orden"]["id_orden"]
        forzar("OrdenProduccion", res["orden"]["id_orden"], estado="completada")   # RN-11
        return sistema.pedidos, res["pedido"]["id_pedido"]
    return preparar


@pytest.mark.parametrize("entidad, origen, destino", PARES,
                         ids=[f"{e}: {o} -> {d}" for e, o, d in PARES])
def test_par_de_estados(registro, forzar, entidad, origen, destino):
    gestor, pk = registro(entidad)
    forzar(entidad, pk, estado=origen)
    if (origen, destino) in PERMITIDAS[entidad]:
        assert gestor.actualizar(pk, estado=destino)["estado"] == destino
    else:
        with pytest.raises(TransicionInvalidaError):
            gestor.actualizar(pk, estado=destino)
        assert gestor.obtener(pk)["estado"] == origen


CREACIONES_INVALIDAS = [(e, s) for e, estados in ESTADOS.items() for s in estados if s != INICIAL[e]]


@pytest.mark.parametrize("entidad, estado", CREACIONES_INVALIDAS,
                         ids=[f"{e} nace en {s}" for e, s in CREACIONES_INVALIDAS])
def test_solo_se_crea_en_el_estado_inicial(sistema, entidad, estado):
    with pytest.raises(TransicionInvalidaError):
        sistema.gestor(entidad).crear(estado=estado)
