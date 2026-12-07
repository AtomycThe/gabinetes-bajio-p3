"""Operaciones integradas: los cuatro puntos de integracion entre P1, P2 y P3.

1. Pedido -> orden de produccion          (liberar_orden)
2. Orden -> inventario, todo o nada       (liberar_orden)
3. Linea de ensamblaje -> capacidad       (planificacion.tiempo_estimado)
4. Gabinete terminado -> pedido -> ruta   (almacenar_gabinete, despachar_pedido)
"""
from datetime import date, datetime

from .excepciones import (CapacidadAlmacenError, ReglaNegocioError, StockInsuficienteError,
                          TransicionInvalidaError)
from .planificacion import tiempo_estimado


class Operaciones:
    def __init__(self, sistema):
        self.s = sistema

    # ---------- P1 / compras ----------
    def requerimiento(self, cantidad):
        """Materia prima necesaria para 'cantidad' gabinetes, segun la lista de materiales."""
        lista = self.s.lista_materiales.listar()
        if not lista:
            raise ReglaNegocioError("La lista de materiales esta vacia")
        return {r["id_material"]: r["cantidad_por_gabinete"] * cantidad for r in lista}

    def faltantes(self, cantidad):
        """RN-03: materiales cuyo stock, respetando el stock minimo, no cubre 'cantidad' gabinetes."""
        resultado = {}
        for material, requerido in self.requerimiento(cantidad).items():
            falta = self.s.inventario.faltante(material, requerido)
            if falta > 0:
                resultado[material] = falta
        return resultado

    def evaluar_solicitud(self, id_solicitud):
        """en_evaluacion -> aprobada, o -> pendiente generando ordenes de compra (RN-06)."""
        sol = self.s.solicitudes.obtener(id_solicitud)
        if sol["estado"] != "en_evaluacion":
            raise TransicionInvalidaError(
                f"Solicitud '{id_solicitud}' esta '{sol['estado']}'; solo se evalua en 'en_evaluacion'")
        with self.s.bd.transaccion():
            faltantes = self.faltantes(sol["cantidad"])
            if not faltantes:
                self.s.solicitudes.actualizar(id_solicitud, estado="aprobada")
                return {"estado": "aprobada", "faltantes": {}, "ordenes_compra": []}
            compras = []
            for material, falta in faltantes.items():
                en_camino = sum(c["cantidad"] for c in self.s.ordenes_compra.listar(
                    id_material=material, estado="pedido"))
                if falta - en_camino > 0:
                    compras.append(self.s.ordenes_compra.crear(
                        id_material=material, cantidad=falta - en_camino))
            self.s.solicitudes.actualizar(id_solicitud, estado="pendiente")
            return {"estado": "pendiente", "faltantes": faltantes, "ordenes_compra": compras}

    def recibir_orden_compra(self, id_compra):
        """RN-05: el stock se incrementa una sola vez, porque 'recibido' es estado final."""
        actual = self.s.ordenes_compra.obtener(id_compra)
        if actual["estado"] != "pedido":
            raise TransicionInvalidaError(
                f"OrdenCompra '{id_compra}' ya esta '{actual['estado']}'; no se vuelve a recibir")
        with self.s.bd.transaccion():
            compra = self.s.ordenes_compra.actualizar(id_compra, estado="recibido")
            self.s.inventario.ingresar(compra["id_material"], compra["cantidad"])
        return compra

    def reevaluar_pendientes(self):
        """Pasa las solicitudes 'pendiente' a 'en_evaluacion' y las evalua de nuevo."""
        resultados = {}
        for sol in self.s.solicitudes.listar(estado="pendiente"):
            self.s.solicitudes.actualizar(sol["id_solicitud"], estado="en_evaluacion")
            resultados[sol["id_solicitud"]] = self.evaluar_solicitud(sol["id_solicitud"])
        return resultados

    # ---------- P3 / almacen ----------
    def capacidad_disponible(self, id_almacen):
        """RN-09: capacidad - ocupacion - gabinetes de ordenes en curso que ya apuntan a ese almacen."""
        alm = self.s.almacenes.obtener(id_almacen)
        reservado = 0
        for orden in self.s.ordenes.listar(id_almacen=id_almacen, estado="en_produccion"):
            almacenados = len(self.s.gabinetes.listar(id_orden=orden["id_orden"], estado="almacenado"))
            reservado += orden["cantidad"] - almacenados
        return alm["capacidad"] - alm["ocupacion_actual"] - reservado

    def elegir_almacen(self, cantidad):
        for alm in self.s.almacenes.listar():
            if self.capacidad_disponible(alm["id_almacen"]) >= cantidad:
                return alm["id_almacen"]
        raise CapacidadAlmacenError(f"Ningun almacen tiene espacio para {cantidad} gabinetes")

    # ---------- Integracion 1 y 2: liberacion de la orden ----------
    def liberar_orden(self, id_solicitud, id_ruta=None, ahora=None):
        """Libera una orden de produccion y genera su Pedido: todo o nada (RN-04, RN-07).

        Exige una Solicitud 'aprobada' y que no tenga ya una orden.
        """
        ahora = ahora or datetime.now().replace(microsecond=0)
        s = self.s
        with s.bd.transaccion():
            sol = s.solicitudes.obtener(id_solicitud)
            if sol["estado"] != "aprobada":
                raise ReglaNegocioError(
                    f"Solicitud '{id_solicitud}' esta '{sol['estado']}'; debe estar 'aprobada'")
            if s.ordenes.listar(id_solicitud=id_solicitud):
                raise ReglaNegocioError(f"Solicitud '{id_solicitud}' ya tiene orden de produccion")
            cantidad = sol["cantidad"]
            faltantes = self.faltantes(cantidad)               # se verifica TODO antes de descontar
            if faltantes:
                raise StockInsuficienteError(f"No se libera la orden; faltan: {faltantes}")
            almacen = self.elegir_almacen(cantidad)
            for material, requerido in self.requerimiento(cantidad).items():
                s.inventario.retirar(material, requerido)
            orden = s.ordenes.crear(
                cantidad=cantidad, tiempo_estimado=tiempo_estimado(s.estaciones.listar(), cantidad),
                fecha_hora_inicio=ahora, id_solicitud=id_solicitud, id_almacen=almacen)
            gabinetes = [s.gabinetes.crear(id_orden=orden["id_orden"])["id_gabinete"]
                         for _ in range(cantidad)]
            pedido = s.pedidos.crear(
                fecha_entrega=sol["fecha_entrega"], ruta_solicitada=sol["ruta_solicitada"],
                id_ruta=id_ruta or self._resolver_ruta(sol["ruta_solicitada"]),
                id_orden=orden["id_orden"], id_cliente=sol["id_cliente"])
        return {"orden": orden, "pedido": pedido, "gabinetes": gabinetes}

    def _resolver_ruta(self, ruta_solicitada):
        for ruta in self.s.rutas.listar():
            if ruta_solicitada in (ruta["id_ruta"], ruta["destino"]):
                return ruta["id_ruta"]
        raise ReglaNegocioError(f"No se encontro una ruta para '{ruta_solicitada}'")

    # ---------- Integracion 4: gabinete terminado -> pedido -> ruta ----------
    def almacenar_gabinete(self, id_gabinete, ahora=None):
        """terminado -> almacenado; suma 1 a la ocupacion y completa la orden si ya no falta ninguno."""
        s = self.s
        with s.bd.transaccion():
            gab = s.gabinetes.obtener(id_gabinete)
            if gab["estado"] != "terminado":       # evita sumar dos veces el mismo gabinete
                raise TransicionInvalidaError(
                    f"Gabinete '{id_gabinete}' esta '{gab['estado']}'; solo se almacena si esta 'terminado'")
            orden = s.ordenes.obtener(gab["id_orden"])
            s.gabinetes.actualizar(id_gabinete, estado="almacenado", id_estacion=None)
            alm = s.almacenes.obtener(orden["id_almacen"])
            s.almacenes.actualizar(alm["id_almacen"], ocupacion_actual=alm["ocupacion_actual"] + 1)
            if all(g["estado"] == "almacenado" for g in s.gabinetes.listar(id_orden=orden["id_orden"])):
                s.ordenes.actualizar(orden["id_orden"], estado="completada",
                                     fecha_hora_fin=ahora or datetime.now().replace(microsecond=0))
        return s.gabinetes.obtener(id_gabinete)

    def despachar_pedido(self, id_pedido, fecha_envio=None):
        """pendiente -> en_curso solo si la orden esta completada (RN-11); libera el almacen."""
        s = self.s
        with s.bd.transaccion():
            pedido = s.pedidos.obtener(id_pedido)
            if pedido["estado"] != "pendiente":    # evita restar dos veces la ocupacion del almacen
                raise TransicionInvalidaError(
                    f"Pedido '{id_pedido}' esta '{pedido['estado']}'; solo se despacha si esta 'pendiente'")
            orden = s.ordenes.obtener(pedido["id_orden"])
            if orden["estado"] != "completada":
                raise ReglaNegocioError(
                    f"Pedido '{id_pedido}': la orden '{orden['id_orden']}' esta '{orden['estado']}'")
            pedido = s.pedidos.actualizar(id_pedido, estado="en_curso",
                                          fecha_envio=fecha_envio or date.today())
            alm = s.almacenes.obtener(orden["id_almacen"])
            s.almacenes.actualizar(alm["id_almacen"],
                                   ocupacion_actual=alm["ocupacion_actual"] - orden["cantidad"])
        return pedido

    def confirmar_entrega(self, id_pedido):
        return self.s.pedidos.actualizar(id_pedido, estado="completado")
