"""Demostracion de punta a punta (evidencia para el Cap. 2 / diapositiva 9). Uso: python demo.py"""
import shutil
from datetime import date, datetime

from gabinetes_bajio import Operaciones, Sistema
from gabinetes_bajio.datos_semilla import sembrar_catalogos, sembrar_ejemplo
from gabinetes_bajio.excepciones import ErrorSistema
from gabinetes_bajio.planificacion import cronograma, tiempo_estimado

shutil.rmtree("datos_demo", ignore_errors=True)
s = Sistema("datos_demo")
op = Operaciones(s)
sembrar_catalogos(s)
sembrar_ejemplo(s)


def titulo(t):
    print(f"\n=== {t} ===")


def stock():
    return {m["id_material"]: m["stock_actual"] for m in s.inventario.listar()}


titulo("1. Tiempo estimado T(n) = 58 + 14(n-1)")
est = s.estaciones.listar()
print("T(1) =", tiempo_estimado(est, 1), "| T(20) =", tiempo_estimado(est, 20))
print("Cronograma, gabinete C termina en el minuto:", cronograma(est, 3)[2][-1][1])

titulo("2. Solicitud de 20 gabinetes: evaluacion y liberacion de la orden")
sol = s.solicitudes.crear(cantidad=20, fecha_recibida=date(2026, 12, 1), fecha_entrega=date(2026, 12, 15),
                          ruta_solicitada="Leon", id_cliente="CLI-001")
print("Stock antes:", stock())
print("Evaluacion:", op.evaluar_solicitud(sol["id_solicitud"]))
res = op.liberar_orden(sol["id_solicitud"], ahora=datetime(2026, 12, 2, 8, 0))
print("Orden:", res["orden"]["id_orden"], "| tiempo_estimado:", res["orden"]["tiempo_estimado"],
      "| almacen:", res["orden"]["id_almacen"])
print("Pedido:", res["pedido"]["id_pedido"], res["pedido"]["estado"], "ruta", res["pedido"]["id_ruta"])
print("Gabinetes:", res["gabinetes"][0], "...", res["gabinetes"][-1], f"({len(res['gabinetes'])})")
print("Stock despues:", stock())

titulo("3. Todo o nada: si el stock cambia tras la aprobacion, no se descuenta nada")
sol_b = s.solicitudes.crear(cantidad=10, fecha_recibida=date(2026, 12, 2), fecha_entrega=date(2026, 12, 18),
                            ruta_solicitada="Leon", id_cliente="CLI-001")
op.evaluar_solicitud(sol_b["id_solicitud"])
s.inventario.actualizar("MP-004", stock_actual=160)     # otro consumo dejo el cable corto
antes = stock()
try:
    op.liberar_orden(sol_b["id_solicitud"])
except ErrorSistema as e:
    print(type(e).__name__, "->", e)
print("Inventario sin cambios:", stock() == antes)
s.inventario.actualizar("MP-004", stock_actual=440)     # se restaura para el resto de la demo
s.solicitudes.eliminar(sol_b["id_solicitud"])

titulo("4. Solicitud sin materia prima: pendiente, compra, recepcion y reevaluacion")
sol2 = s.solicitudes.crear(cantidad=100, fecha_recibida=date(2026, 12, 2), fecha_entrega=date(2026, 12, 20),
                           ruta_solicitada="RUTA-02", id_cliente="CLI-001")
r = op.evaluar_solicitud(sol2["id_solicitud"])
print("Estado:", r["estado"], "| faltantes:", r["faltantes"])
for c in r["ordenes_compra"]:
    op.recibir_orden_compra(c["id_compra"])
print("Reevaluacion:", op.reevaluar_pendientes())

titulo("5. Estados: terminar, almacenar, completar orden y entregar el pedido")
try:
    op.despachar_pedido(res["pedido"]["id_pedido"])
except ErrorSistema as e:
    print("Antes de terminar:", type(e).__name__, "->", e)
for g in res["gabinetes"]:
    s.gabinetes.actualizar(g, estado="en_produccion")
    s.gabinetes.actualizar(g, estado="terminado")
    op.almacenar_gabinete(g, ahora=datetime(2026, 12, 2, 13, 24))
print("Orden:", s.ordenes.obtener(res["orden"]["id_orden"])["estado"],
      "| ocupacion almacen:", s.almacenes.obtener(res["orden"]["id_almacen"])["ocupacion_actual"])
print("Despacho:", op.despachar_pedido(res["pedido"]["id_pedido"], date(2026, 12, 3))["estado"])
print("Entrega:", op.confirmar_entrega(res["pedido"]["id_pedido"])["estado"])
try:
    s.pedidos.actualizar(res["pedido"]["id_pedido"], estado="pendiente")
except ErrorSistema as e:
    print("Transicion indebida:", type(e).__name__, "->", e)
print("\nArchivos CSV generados en datos_demo/")
