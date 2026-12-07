"""Datos iniciales. Los catalogos reales vienen del Cap. 1; los de ejemplo son solo para demostrar."""


def sembrar_catalogos(s):
    """REALES (Cap. 1): estaciones, materiales con su stock minimo y lista de materiales por gabinete.

    El stock_actual de cada material es de EJEMPLO: reemplazar por el inventario real del caso.
    """
    estaciones = [
        ("EST-01", "Corte de lamina", 1, 6, 2), ("EST-02", "Doblez", 2, 8, 2),
        ("EST-03", "Soldadura y Armado", 3, 12, 2), ("EST-04", "Pintura electrostatica", 4, 10, 2),
        ("EST-05", "Ensamble electrico", 5, 9, 2), ("EST-06", "Empaque", 6, 3, 0),
    ]
    for id_, nombre, seq, std, insp in estaciones:
        s.estaciones.crear(id_estacion=id_, nombre=nombre, secuencia=seq, tiempo_estandar=std,
                           tiempo_inspeccion=insp)
    materiales = [  # id, descripcion, stock_actual (EJEMPLO), stock_minimo, unidad, cantidad por gabinete
        ("MP-001", "Lamina de acero calibre 20", 600, 200, "kg", 6),
        ("MP-002", "Tornillo hexagonal 1/4\"", 12000, 5000, "piezas", 16),
        ("MP-003", "Pintura industrial gris RAL 7035", 300, 100, "litros", 0.5),
        ("MP-004", "Cable electrico calibre 12 AWG", 500, 150, "metros", 3),
    ]
    for id_, desc, stock, minimo, unidad, por_gabinete in materiales:
        s.inventario.crear(id_material=id_, descripcion=desc, stock_actual=stock,
                           stock_minimo=minimo, unidad_medida=unidad)
        s.lista_materiales.crear(id_material=id_, cantidad_por_gabinete=por_gabinete)


def sembrar_ejemplo(s):
    """DE EJEMPLO (inventados para la demostracion): reemplazar por los datos reales de P2."""
    s.clientes.crear(nombre="Cliente de Ejemplo S.A.", ciudad="Leon", telefono="4770000000")
    s.rutas.crear(origen="Celaya", destino="Leon", distancia_km=100, tiempo_estimado_horas=1.5)
    s.rutas.crear(origen="Celaya", destino="Queretaro", distancia_km=55, tiempo_estimado_horas=1)
    s.almacenes.crear(capacidad=50, ocupacion_actual=0)
    s.almacenes.crear(capacidad=200, ocupacion_actual=0)
