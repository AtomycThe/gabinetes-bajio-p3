"""Calculo de tiempos de la linea (RN-08). Los tiempos de inspeccion cuentan como parte de cada estacion."""
from .excepciones import ReglaNegocioError


def tiempos_por_estacion(estaciones):
    """Lista ordenada por secuencia con el tiempo total (produccion + inspeccion) de cada estacion."""
    if not estaciones:
        raise ReglaNegocioError("No hay estaciones de produccion registradas")
    ordenadas = sorted(estaciones, key=lambda e: e["secuencia"])
    return [e["tiempo_estandar"] + e["tiempo_inspeccion"] for e in ordenadas]


def tiempo_estimado(estaciones, n):
    """T(n) = suma de los tiempos de una unidad + (n - 1) * tiempo de la estacion mas lenta.

    Con las 6 estaciones del caso: 58 + 14 * (n - 1).
    """
    if n < 1:
        raise ReglaNegocioError("La cantidad de gabinetes debe ser al menos 1")
    tiempos = tiempos_por_estacion(estaciones)
    return sum(tiempos) + (n - 1) * max(tiempos)


def cronograma(estaciones, n):
    """Minuto de inicio y fin de cada gabinete en cada estacion (sin bloqueo entre estaciones).

    inicio(g, e) = max(fin(g, e-1), fin(g-1, e)); devuelve una lista por gabinete con tuplas (inicio, fin).
    """
    tiempos = tiempos_por_estacion(estaciones)
    resultado = []
    for g in range(n):
        fila = []
        for e, duracion in enumerate(tiempos):
            listo_gabinete = fila[e - 1][1] if e > 0 else 0
            listo_estacion = resultado[g - 1][e][1] if g > 0 else 0
            inicio = max(listo_gabinete, listo_estacion)
            fila.append((inicio, inicio + duracion))
        resultado.append(fila)
    return resultado
