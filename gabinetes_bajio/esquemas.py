"""Esquema de datos: una Tabla por entidad del diagrama entidad-relacion del Cap. 1.

Cada Tabla se persiste en un CSV. Los nombres de columnas coinciden con el ER
(salvo 'telefono', sin acento, para evitar problemas de codificacion).
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Campo:
    nombre: str
    tipo: str = "str"              # str | int | float | date | datetime
    obligatorio: bool = True
    fk: str = None                 # nombre de la entidad referenciada
    valores: tuple = None          # catalogo permitido (enum)
    minimo: float = None


@dataclass(frozen=True)
class Tabla:
    nombre: str
    archivo: str
    pk: str
    prefijo: str                   # None: la llave la captura el usuario
    ancho: int
    campos: tuple


ESTADOS_SOLICITUD = ("en_evaluacion", "aprobada", "pendiente")
ESTADOS_COMPRA = ("pedido", "recibido")
ESTADOS_ORDEN = ("en_produccion", "completada")
ESTADOS_PEDIDO = ("pendiente", "en_curso", "completado")
ESTADOS_GABINETE = ("pendiente", "en_produccion", "en_espera", "terminado", "almacenado")
ESTADOS_ESTACION = ("disponible", "ocupada")
RESULTADOS_INSPECCION = ("aprobada", "rechazada")

TABLAS = (
    Tabla("Cliente", "clientes.csv", "id_cliente", "CLI-", 3, (
        Campo("id_cliente"), Campo("nombre"), Campo("ciudad"), Campo("telefono"),
    )),
    Tabla("Ruta", "rutas.csv", "id_ruta", "RUTA-", 2, (
        Campo("id_ruta"), Campo("origen"), Campo("destino"),
        Campo("distancia_km", "float", minimo=0), Campo("tiempo_estimado_horas", "float", minimo=0),
    )),
    Tabla("Almacen", "almacenes.csv", "id_almacen", "ALMC-", 2, (
        Campo("id_almacen"), Campo("capacidad", "int", minimo=1),
        Campo("ocupacion_actual", "int", minimo=0),
    )),
    Tabla("Inventario", "inventario.csv", "id_material", "MP-", 3, (
        Campo("id_material"), Campo("descripcion"),
        Campo("stock_actual", "float", minimo=0), Campo("stock_minimo", "float", minimo=0),
        Campo("unidad_medida"),
    )),
    Tabla("ListaMateriales", "lista_materiales.csv", "id_material", None, 0, (
        Campo("id_material", fk="Inventario"),
        Campo("cantidad_por_gabinete", "float", minimo=0.001),
    )),
    Tabla("OrdenCompra", "ordenes_compra.csv", "id_compra", "ORC-", 4, (
        Campo("id_compra"), Campo("id_material", fk="Inventario"),
        Campo("estado", valores=ESTADOS_COMPRA), Campo("cantidad", "float", minimo=0.001),
    )),
    Tabla("Solicitud", "solicitudes.csv", "id_solicitud", "SOL-", 4, (
        Campo("id_solicitud"), Campo("cantidad", "int", minimo=1),
        Campo("fecha_recibida", "date"), Campo("fecha_entrega", "date"),
        Campo("estado", valores=ESTADOS_SOLICITUD), Campo("ruta_solicitada"),
        Campo("id_cliente", fk="Cliente"),
    )),
    Tabla("OrdenProduccion", "ordenes_produccion.csv", "id_orden", "ORP-", 4, (
        Campo("id_orden"), Campo("cantidad", "int", minimo=1),
        Campo("tiempo_estimado", "float", minimo=0),
        Campo("fecha_hora_inicio", "datetime"),
        Campo("fecha_hora_fin", "datetime", obligatorio=False),
        Campo("estado", valores=ESTADOS_ORDEN),
        Campo("id_solicitud", fk="Solicitud"),
        Campo("id_almacen", fk="Almacen"),
    )),
    Tabla("Pedido", "pedidos.csv", "id_pedido", "PED-", 4, (
        Campo("id_pedido"), Campo("fecha_entrega", "date"),
        Campo("fecha_envio", "date", obligatorio=False), Campo("ruta_solicitada"),
        Campo("estado", valores=ESTADOS_PEDIDO),
        Campo("id_ruta", fk="Ruta"), Campo("id_orden", fk="OrdenProduccion"),
        Campo("id_cliente", fk="Cliente"),
    )),
    Tabla("EstacionProduccion", "estaciones.csv", "id_estacion", "EST-", 2, (
        Campo("id_estacion"), Campo("nombre"), Campo("secuencia", "int", minimo=1),
        Campo("tiempo_estandar", "float", minimo=0), Campo("tiempo_inspeccion", "float", minimo=0),
        Campo("estado", valores=ESTADOS_ESTACION),
    )),
    Tabla("Gabinete", "gabinetes.csv", "id_gabinete", "GAB-400-", 5, (
        Campo("id_gabinete"), Campo("id_orden", fk="OrdenProduccion"),
        Campo("id_estacion", fk="EstacionProduccion", obligatorio=False),
        Campo("estado", valores=ESTADOS_GABINETE),
    )),
    Tabla("RegistroProduccion", "registros_produccion.csv", "id_registro", "REP-", 3, (
        Campo("id_registro"), Campo("id_gabinete", fk="Gabinete"),
        Campo("id_estacion", fk="EstacionProduccion"),
        Campo("fecha_hora_llegada", "datetime"),
        Campo("fecha_hora_inicio", "datetime", obligatorio=False),
        Campo("fecha_hora_fin", "datetime", obligatorio=False),
        Campo("tiempo_real", "float", obligatorio=False, minimo=0),
        Campo("tiempo_espera", "float", obligatorio=False, minimo=0),
    )),
    Tabla("Inspeccion", "inspecciones.csv", "id_inspeccion", "INS-", 3, (
        Campo("id_inspeccion"), Campo("id_registro", fk="RegistroProduccion"),
        Campo("fecha_hora", "datetime"), Campo("resultado", valores=RESULTADOS_INSPECCION),
        Campo("observaciones", obligatorio=False), Campo("tiempo_real", "float", minimo=0),
    )),
)

TABLAS_POR_NOMBRE = {t.nombre: t for t in TABLAS}
