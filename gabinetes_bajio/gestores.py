"""Gestores con reglas propias: inventario, solicitud, almacen y registro de produccion."""
import math

from .excepciones import (IntegridadReferencialError, ReglaNegocioError, StockInsuficienteError,
                          ValidacionError)
from .gestor import Gestor


def cantidad_positiva(valor, operacion):
    """Convierte la cantidad de un movimiento a numero; debe ser finita y mayor que cero."""
    try:
        if isinstance(valor, bool):
            raise ValueError
        cantidad = float(valor)
    except (TypeError, ValueError):
        raise ValidacionError(f"la cantidad a {operacion} debe ser un numero: {valor!r}") from None
    if not math.isfinite(cantidad) or cantidad <= 0:
        raise ValidacionError(f"la cantidad a {operacion} debe ser mayor que cero: {valor!r}")
    return cantidad


class GestorInventario(Gestor):
    """P1: existencias, retiros e ingresos con validaciones (RN-02, RN-03)."""

    def retirar(self, id_material, cantidad):
        """RN-02/RN-03: el retiro debe ser > 0 y el inventario resultante no puede quedar bajo el stock minimo."""
        cantidad = cantidad_positiva(cantidad, "retirar")
        material = self.obtener(id_material)
        if material["stock_actual"] - cantidad < material["stock_minimo"]:
            raise StockInsuficienteError(
                f"{id_material}: retirar {cantidad} {material['unidad_medida']} dejaria el stock en "
                f"{material['stock_actual'] - cantidad}, por debajo del minimo {material['stock_minimo']}")
        return self.actualizar(id_material, stock_actual=material["stock_actual"] - cantidad)

    def ingresar(self, id_material, cantidad):
        cantidad = cantidad_positiva(cantidad, "ingresar")
        material = self.obtener(id_material)
        return self.actualizar(id_material, stock_actual=material["stock_actual"] + cantidad)

    def faltante(self, id_material, requerido):
        """RN-03: cantidad que falta para requerir 'requerido' sin bajar del stock minimo."""
        m = self.obtener(id_material)
        return max(0.0, requerido - (m["stock_actual"] - m["stock_minimo"]))


class GestorSolicitud(Gestor):
    def validar_negocio(self, fila):
        if fila["fecha_entrega"] < fila["fecha_recibida"]:
            raise ValidacionError("Solicitud: fecha_entrega no puede ser anterior a fecha_recibida")


class GestorAlmacen(Gestor):
    def validar_negocio(self, fila):
        """RN-09: la ocupacion nunca excede la capacidad."""
        if fila["ocupacion_actual"] > fila["capacidad"]:
            from .excepciones import CapacidadAlmacenError
            raise CapacidadAlmacenError(
                f"Almacen {fila['id_almacen']}: ocupacion {fila['ocupacion_actual']} excede "
                f"capacidad {fila['capacidad']}")


class GestorRegistroProduccion(Gestor):
    def validar_negocio(self, fila):
        """RN-13: llegada <= inicio <= fin; tiempo_espera y tiempo_real se calculan en minutos."""
        llegada, inicio, fin = (fila["fecha_hora_llegada"], fila["fecha_hora_inicio"],
                                fila["fecha_hora_fin"])
        if inicio is not None:
            if inicio < llegada:
                raise ValidacionError("RegistroProduccion: inicio anterior a la llegada")
            fila["tiempo_espera"] = (inicio - llegada).total_seconds() / 60
        if fin is not None:
            if inicio is None or fin < inicio:
                raise ValidacionError("RegistroProduccion: fin sin inicio o anterior al inicio")
            fila["tiempo_real"] = (fin - inicio).total_seconds() / 60


class GestorGabinete(Gestor):
    def actualizar(self, pk, **cambios):
        """RN-14: un gabinete solo avanza a la estacion siguiente con la inspeccion de la actual aprobada."""
        actual = self._buscar(pk)
        origen, destino = actual["id_estacion"], (cambios.get("id_estacion", actual["id_estacion"]) or None)
        if origen and destino and destino != origen:
            estaciones = {e["id_estacion"]: e for e in self.bd.filas["EstacionProduccion"]}
            if destino not in estaciones:
                raise IntegridadReferencialError(f"Gabinete '{pk}': la estacion '{destino}' no existe")
            if estaciones[destino]["secuencia"] != estaciones[origen]["secuencia"] + 1:
                raise ReglaNegocioError(f"Gabinete '{pk}': {destino} no es la estacion siguiente de {origen}")
            if estaciones[origen]["tiempo_inspeccion"] > 0:
                registros = {r["id_registro"] for r in self.bd.filas["RegistroProduccion"]
                             if r["id_gabinete"] == pk and r["id_estacion"] == origen}
                inspecciones = [i for i in self.bd.filas["Inspeccion"] if i["id_registro"] in registros]
                ultima = max(inspecciones, key=lambda i: (i["fecha_hora"], i["id_inspeccion"]), default=None)
                if ultima is None or ultima["resultado"] != "aprobada":
                    raise ReglaNegocioError(
                        f"Gabinete '{pk}': no avanza de {origen} sin inspeccion aprobada")
        return super().actualizar(pk, **cambios)


class GestorOrdenProduccion(Gestor):
    def actualizar(self, pk, **cambios):
        """RN-10: no se completa mientras haya gabinetes pendientes de fabricacion o almacenamiento."""
        if cambios.get("estado") == "completada":
            pendientes = [g["id_gabinete"] for g in self.bd.filas["Gabinete"]
                          if g["id_orden"] == pk and g["estado"] != "almacenado"]
            if pendientes:
                raise ReglaNegocioError(f"Orden '{pk}': faltan {len(pendientes)} gabinetes por almacenar")
        return super().actualizar(pk, **cambios)


class GestorPedido(Gestor):
    def actualizar(self, pk, **cambios):
        """RN-11: el pedido solo pasa a en_curso si su orden esta completada."""
        if cambios.get("estado") == "en_curso":
            orden = next(o for o in self.bd.filas["OrdenProduccion"]
                         if o["id_orden"] == self._buscar(pk)["id_orden"])
            if orden["estado"] != "completada":
                raise ReglaNegocioError(f"Pedido '{pk}': la orden '{orden['id_orden']}' no esta completada")
        return super().actualizar(pk, **cambios)
