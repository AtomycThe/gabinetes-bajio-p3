"""Maquinas de estado (RN-06, RN-10, RN-11 y RN-12): transiciones permitidas por entidad."""

ESTADO_INICIAL = {
    "Solicitud": "en_evaluacion",
    "OrdenCompra": "pedido",
    "OrdenProduccion": "en_produccion",
    "Pedido": "pendiente",
    "Gabinete": "pendiente",
    "EstacionProduccion": "disponible",
}

TRANSICIONES = {
    "Solicitud": {
        "en_evaluacion": {"aprobada", "pendiente"},
        "pendiente": {"en_evaluacion"},
        "aprobada": set(),
    },
    "OrdenCompra": {"pedido": {"recibido"}, "recibido": set()},
    "OrdenProduccion": {"en_produccion": {"completada"}, "completada": set()},
    "Pedido": {"pendiente": {"en_curso"}, "en_curso": {"completado"}, "completado": set()},
    "Gabinete": {
        "pendiente": {"en_produccion", "en_espera"},   # en_espera: EST-01 no disponible al llegar
        "en_produccion": {"en_espera", "terminado"},
        "en_espera": {"en_produccion"},
        "terminado": {"almacenado"},
        "almacenado": set(),
    },
    "EstacionProduccion": {"disponible": {"ocupada"}, "ocupada": {"disponible"}},
}
