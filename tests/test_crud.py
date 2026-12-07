"""Pruebas de humo del CRUD y de las reglas de negocio (unittest; tambien corren con pytest)."""
import tempfile
import unittest
from datetime import date, datetime

from gabinetes_bajio import Operaciones, Sistema
from gabinetes_bajio.datos_semilla import sembrar_catalogos, sembrar_ejemplo
from gabinetes_bajio.excepciones import (CapacidadAlmacenError, IntegridadReferencialError,
                                         RegistroDuplicadoError, RegistroNoEncontradoError,
                                         ReglaNegocioError, StockInsuficienteError,
                                         TransicionInvalidaError, ValidacionError)
from gabinetes_bajio.planificacion import cronograma, tiempo_estimado


class Base(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.s = Sistema(self._dir.name)
        self.op = Operaciones(self.s)
        sembrar_catalogos(self.s)
        sembrar_ejemplo(self.s)

    def solicitud(self, cantidad=20):
        return self.s.solicitudes.crear(
            cantidad=cantidad, fecha_recibida=date(2026, 12, 1), fecha_entrega=date(2026, 12, 15),
            ruta_solicitada="Leon", id_cliente="CLI-001")["id_solicitud"]

    def stock(self):
        return {m["id_material"]: m["stock_actual"] for m in self.s.inventario.listar()}

    def liberar(self, cantidad=20):
        sol = self.solicitud(cantidad)
        self.op.evaluar_solicitud(sol)
        return self.op.liberar_orden(sol, ahora=datetime(2026, 12, 2, 8, 0))


class TestCrud(Base):
    def test_ids_estandarizados(self):
        self.assertEqual(self.solicitud(), "SOL-0001")
        self.assertEqual(self.s.clientes.crear(nombre="B", ciudad="C", telefono="1")["id_cliente"], "CLI-002")

    def test_obtener_inexistente(self):
        with self.assertRaises(RegistroNoEncontradoError):
            self.s.clientes.obtener("CLI-999")

    def test_duplicado(self):
        with self.assertRaises(RegistroDuplicadoError):
            self.s.clientes.crear(id_cliente="CLI-001", nombre="X", ciudad="Y", telefono="1")

    def test_validacion_tipo_y_rango(self):
        with self.assertRaises(ValidacionError):
            self.s.almacenes.crear(capacidad=0, ocupacion_actual=0)
        with self.assertRaises(ValidacionError):
            self.s.almacenes.crear(capacidad="abc", ocupacion_actual=0)

    def test_fk_inexistente(self):
        with self.assertRaises(IntegridadReferencialError):
            self.s.solicitudes.crear(cantidad=1, fecha_recibida=date(2026, 12, 1),
                                     fecha_entrega=date(2026, 12, 2), ruta_solicitada="Leon",
                                     id_cliente="CLI-404")

    def test_no_borra_referenciado(self):
        self.solicitud()
        with self.assertRaises(IntegridadReferencialError):
            self.s.clientes.eliminar("CLI-001")

    def test_actualizar_y_eliminar(self):
        self.s.clientes.actualizar("CLI-001", ciudad="Celaya")
        self.assertEqual(self.s.clientes.obtener("CLI-001")["ciudad"], "Celaya")
        nuevo = self.s.clientes.crear(nombre="Z", ciudad="Y", telefono="1")["id_cliente"]
        self.s.clientes.eliminar(nuevo)
        with self.assertRaises(RegistroNoEncontradoError):
            self.s.clientes.obtener(nuevo)

    def test_persistencia_csv(self):
        otro = Sistema(self._dir.name)   # relee los CSV
        self.assertEqual(otro.inventario.obtener("MP-001")["stock_minimo"], 200)
        self.assertEqual(len(otro.estaciones.listar()), 6)

    def test_ocupacion_no_excede_capacidad(self):
        with self.assertRaises(CapacidadAlmacenError):
            self.s.almacenes.actualizar("ALMC-01", ocupacion_actual=51)

    def test_registro_calcula_tiempos(self):
        orden = self.liberar()["orden"]["id_orden"]
        gab = self.s.gabinetes.listar(id_orden=orden)[0]["id_gabinete"]
        r = self.s.registros.crear(id_gabinete=gab, id_estacion="EST-01",
                                   fecha_hora_llegada=datetime(2026, 12, 2, 8, 0),
                                   fecha_hora_inicio=datetime(2026, 12, 2, 8, 2),
                                   fecha_hora_fin=datetime(2026, 12, 2, 8, 8))
        self.assertEqual((r["tiempo_espera"], r["tiempo_real"]), (2.0, 6.0))
        with self.assertRaises(ValidacionError):
            self.s.registros.crear(id_gabinete=gab, id_estacion="EST-01",
                                   fecha_hora_llegada=datetime(2026, 12, 2, 8, 5),
                                   fecha_hora_inicio=datetime(2026, 12, 2, 8, 0))


class TestInventario(Base):
    def test_retiro_valido_y_excesivo(self):
        self.s.inventario.retirar("MP-001", 100)
        self.assertEqual(self.stock()["MP-001"], 500)
        with self.assertRaises(StockInsuficienteError):      # 500 - 301 = 199 < stock minimo (200)
            self.s.inventario.retirar("MP-001", 301)
        self.s.inventario.retirar("MP-001", 300)             # queda justo en el minimo: permitido
        self.assertEqual(self.stock()["MP-001"], 200)
        with self.assertRaises(ValidacionError):
            self.s.inventario.retirar("MP-001", 0)

    def test_stock_nunca_negativo(self):
        with self.assertRaises(ValidacionError):
            self.s.inventario.actualizar("MP-001", stock_actual=-1)


class TestPlanificacion(Base):
    def test_formula(self):
        est = self.s.estaciones.listar()
        self.assertEqual(tiempo_estimado(est, 1), 58)
        self.assertEqual(tiempo_estimado(est, 20), 324)

    def test_cronograma_coincide_con_cap1(self):
        c = cronograma(self.s.estaciones.listar(), 7)
        self.assertEqual([g[-1][1] for g in c], [58, 72, 86, 100, 114, 128, 142])
        self.assertEqual(cronograma(self.s.estaciones.listar(), 20)[-1][-1][1], 324)


class TestFlujoIntegrado(Base):
    def test_evaluacion_aprueba(self):
        sol = self.solicitud(20)
        self.assertEqual(self.op.evaluar_solicitud(sol)["estado"], "aprobada")

    def test_evaluacion_pendiente_genera_compra(self):
        sol = self.solicitud(100)   # MP-001: 600 - 200 = 400 disponibles; se requieren 600
        r = self.op.evaluar_solicitud(sol)
        self.assertEqual(r["estado"], "pendiente")
        self.assertIn("MP-001", r["faltantes"])
        self.assertEqual(self.s.ordenes_compra.listar(id_material="MP-001")[0]["estado"], "pedido")

    def test_compra_recibida_una_sola_vez(self):
        r = self.op.evaluar_solicitud(self.solicitud(100))
        c = next(c for c in r["ordenes_compra"] if c["id_material"] == "MP-001")
        antes = self.stock()["MP-001"]
        self.op.recibir_orden_compra(c["id_compra"])
        self.assertEqual(self.stock()["MP-001"], antes + c["cantidad"])
        with self.assertRaises(TransicionInvalidaError):
            self.op.recibir_orden_compra(c["id_compra"])
        self.assertEqual(self.stock()["MP-001"], antes + c["cantidad"])

    def test_reevaluar_aprueba_tras_recibir(self):
        sol = self.solicitud(100)
        for c in self.op.evaluar_solicitud(sol)["ordenes_compra"]:
            self.op.recibir_orden_compra(c["id_compra"])
        self.assertEqual(self.op.reevaluar_pendientes()[sol]["estado"], "aprobada")

    def test_liberar_descuenta_y_genera_todo(self):
        res = self.liberar(20)
        self.assertEqual(self.stock(), {"MP-001": 480, "MP-002": 11680, "MP-003": 290, "MP-004": 440})
        self.assertEqual(res["orden"]["tiempo_estimado"], 324)
        self.assertEqual(len(res["gabinetes"]), 20)
        self.assertEqual(res["gabinetes"][0], "GAB-400-00001")
        self.assertEqual(res["pedido"]["estado"], "pendiente")
        self.assertEqual(res["pedido"]["id_orden"], res["orden"]["id_orden"])

    def test_todo_o_nada_no_descuenta(self):
        sol = self.solicitud(20)
        self.op.evaluar_solicitud(sol)
        self.s.inventario.actualizar("MP-003", stock_actual=105)   # otro consumo dejo la pintura corta
        antes = self.stock()
        with self.assertRaises(StockInsuficienteError):
            self.op.liberar_orden(sol)
        self.assertEqual(self.stock(), antes)
        self.assertEqual(self.s.ordenes.listar(), [])

    def test_todo_o_nada_con_un_solo_material_faltante(self):
        sol = self.solicitud(10)
        self.op.evaluar_solicitud(sol)
        self.s.inventario.actualizar("MP-004", stock_actual=160)   # solo alcanza el cable para 3 gabinetes
        antes = self.stock()
        with self.assertRaises(StockInsuficienteError):
            self.op.liberar_orden(sol)
        self.assertEqual(self.stock(), antes)

    def test_rollback_si_falla_a_mitad(self):
        sol = self.solicitud(20)
        self.op.evaluar_solicitud(sol)
        self.s.solicitudes.actualizar(sol, ruta_solicitada="Atlantida")   # sin ruta: falla al crear el pedido
        antes = self.stock()
        with self.assertRaises(ReglaNegocioError):
            self.op.liberar_orden(sol)
        self.assertEqual(self.stock(), antes)
        self.assertEqual(self.s.ordenes.listar(), [])
        self.assertEqual(self.s.gabinetes.listar(), [])

    def test_no_hay_orden_sin_solicitud(self):
        with self.assertRaises(ValidacionError):
            self.s.ordenes.crear(cantidad=1, tiempo_estimado=58, fecha_hora_inicio=datetime(2026, 12, 2, 8, 0),
                                 id_almacen="ALMC-01")

    def test_orden_no_se_completa_con_gabinetes_pendientes(self):
        res = self.liberar(2)
        with self.assertRaises(ReglaNegocioError):
            self.s.ordenes.actualizar(res["orden"]["id_orden"], estado="completada")

    def test_pedido_no_pasa_a_en_curso_sin_orden_completada(self):
        res = self.liberar(2)
        with self.assertRaises(ReglaNegocioError):
            self.s.pedidos.actualizar(res["pedido"]["id_pedido"], estado="en_curso")

    def test_ocupacion_no_negativa(self):
        with self.assertRaises(ValidacionError):
            self.s.almacenes.actualizar("ALMC-01", ocupacion_actual=-1)

    def test_gabinete_no_avanza_sin_inspeccion_aprobada(self):
        g = self.liberar(1)["gabinetes"][0]
        self.s.gabinetes.actualizar(g, estado="en_produccion", id_estacion="EST-01")
        reg = self.s.registros.crear(id_gabinete=g, id_estacion="EST-01",
                                     fecha_hora_llegada=datetime(2026, 12, 2, 8, 0))["id_registro"]
        with self.assertRaises(ReglaNegocioError):                       # sin inspeccion
            self.s.gabinetes.actualizar(g, id_estacion="EST-02")
        self.s.inspecciones.crear(id_registro=reg, fecha_hora=datetime(2026, 12, 2, 8, 8),
                                  resultado="rechazada", tiempo_real=2)
        with self.assertRaises(ReglaNegocioError):                       # rechazada
            self.s.gabinetes.actualizar(g, id_estacion="EST-02")
        self.s.inspecciones.crear(id_registro=reg, fecha_hora=datetime(2026, 12, 2, 8, 20),
                                  resultado="aprobada", tiempo_real=2)
        with self.assertRaises(ReglaNegocioError):                       # no salta estaciones
            self.s.gabinetes.actualizar(g, id_estacion="EST-03")
        self.s.gabinetes.actualizar(g, id_estacion="EST-02")             # reinspeccion aprobada: avanza
        self.assertEqual(self.s.gabinetes.obtener(g)["id_estacion"], "EST-02")

    def test_no_libera_solicitud_no_aprobada_ni_dos_veces(self):
        sol = self.solicitud(20)
        with self.assertRaises(ReglaNegocioError):
            self.op.liberar_orden(sol)
        self.op.evaluar_solicitud(sol)
        self.op.liberar_orden(sol)
        with self.assertRaises(ReglaNegocioError):
            self.op.liberar_orden(sol)

    def test_almacen_sin_espacio(self):
        with self.assertRaises(CapacidadAlmacenError):
            self.op.elegir_almacen(1000)

    def test_reserva_de_almacen(self):
        sol = self.solicitud(40)
        self.op.evaluar_solicitud(sol)
        self.op.liberar_orden(sol)                   # ALMC-01 (50) queda con 10 libres reservados
        self.assertEqual(self.op.elegir_almacen(20), "ALMC-02")

    def test_estados_gabinete_y_pedido(self):
        res = self.liberar(2)
        g = res["gabinetes"][0]
        with self.assertRaises(TransicionInvalidaError):
            self.s.gabinetes.actualizar(g, estado="almacenado")      # no puede saltarse etapas
        with self.assertRaises(TransicionInvalidaError):
            self.s.pedidos.actualizar(res["pedido"]["id_pedido"], estado="completado")
        with self.assertRaises(TransicionInvalidaError):
            self.s.solicitudes.crear(cantidad=1, fecha_recibida=date(2026, 12, 1),
                                     fecha_entrega=date(2026, 12, 2), ruta_solicitada="Leon",
                                     id_cliente="CLI-001", estado="aprobada")

    def test_ciclo_completo_hasta_entrega(self):
        res = self.liberar(3)
        pid = res["pedido"]["id_pedido"]
        with self.assertRaises(ReglaNegocioError):
            self.op.despachar_pedido(pid)                             # orden aun no completada
        for g in res["gabinetes"]:
            self.s.gabinetes.actualizar(g, estado="en_produccion")
            self.s.gabinetes.actualizar(g, estado="terminado")
            self.op.almacenar_gabinete(g)
        self.assertEqual(self.s.ordenes.obtener(res["orden"]["id_orden"])["estado"], "completada")
        self.assertEqual(self.s.almacenes.obtener("ALMC-01")["ocupacion_actual"], 3)
        self.op.despachar_pedido(pid, date(2026, 12, 3))
        self.assertEqual(self.s.almacenes.obtener("ALMC-01")["ocupacion_actual"], 0)
        self.assertEqual(self.op.confirmar_entrega(pid)["estado"], "completado")


if __name__ == "__main__":
    unittest.main()
