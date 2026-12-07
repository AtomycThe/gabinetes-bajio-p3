"""Excepciones propias del sistema (todas heredan de ErrorSistema)."""


class ErrorSistema(Exception):
    """Base de todas las excepciones del sistema."""


class ValidacionError(ErrorSistema):
    """Dato faltante, con tipo incorrecto, fuera de rango o fuera del catalogo permitido."""


class RegistroNoEncontradoError(ErrorSistema):
    """El identificador solicitado no existe en la entidad."""


class RegistroDuplicadoError(ErrorSistema):
    """Ya existe un registro con la misma llave primaria."""


class IntegridadReferencialError(ErrorSistema):
    """Llave foranea inexistente o intento de borrar un registro referenciado."""


class TransicionInvalidaError(ErrorSistema):
    """Cambio de estado no permitido por la maquina de estados."""


class StockInsuficienteError(ErrorSistema):
    """La materia prima no alcanza (o dejaria el inventario por debajo del stock minimo)."""


class CapacidadAlmacenError(ErrorSistema):
    """Ningun almacen tiene espacio suficiente, o se excederia su capacidad."""


class ReglaNegocioError(ErrorSistema):
    """Violacion de una regla de negocio que no encaja en las anteriores."""
