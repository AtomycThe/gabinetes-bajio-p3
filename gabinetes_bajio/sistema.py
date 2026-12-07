"""Punto de entrada: crea la base de datos y un gestor por entidad."""
from .base_datos import BaseDatos
from .gestor import Gestor
from .gestores import (GestorAlmacen, GestorGabinete, GestorInventario, GestorOrdenProduccion,
                       GestorPedido, GestorRegistroProduccion, GestorSolicitud)


class Sistema:
    def __init__(self, carpeta="datos"):
        self.bd = BaseDatos(carpeta)
        bd = self.bd
        self.clientes = Gestor(bd, "Cliente")
        self.rutas = Gestor(bd, "Ruta")
        self.almacenes = GestorAlmacen(bd, "Almacen")
        self.inventario = GestorInventario(bd, "Inventario")
        self.lista_materiales = Gestor(bd, "ListaMateriales")
        self.ordenes_compra = Gestor(bd, "OrdenCompra")
        self.solicitudes = GestorSolicitud(bd, "Solicitud")
        self.ordenes = GestorOrdenProduccion(bd, "OrdenProduccion")
        self.pedidos = GestorPedido(bd, "Pedido")
        self.estaciones = Gestor(bd, "EstacionProduccion")
        self.gabinetes = GestorGabinete(bd, "Gabinete")
        self.registros = GestorRegistroProduccion(bd, "RegistroProduccion")
        self.inspecciones = Gestor(bd, "Inspeccion")

    def gestor(self, entidad):
        """Devuelve el gestor de una entidad por su nombre (p. ej. 'Cliente')."""
        for gestor in vars(self).values():
            if isinstance(gestor, Gestor) and gestor.tabla.nombre == entidad:
                return gestor
        raise KeyError(entidad)
