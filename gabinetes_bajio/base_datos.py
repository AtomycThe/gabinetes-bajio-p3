"""Persistencia en CSV con transacciones en memoria (snapshot y restauracion)."""
import copy
import csv
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from .esquemas import TABLAS, TABLAS_POR_NOMBRE
from .excepciones import ValidacionError


def convertir(campo, valor):
    """Convierte 'valor' al tipo del campo. Devuelve None si el campo opcional viene vacio."""
    if valor is None or (isinstance(valor, str) and valor.strip() == ""):
        if campo.obligatorio:
            raise ValidacionError(f"'{campo.nombre}' es obligatorio")
        return None
    try:
        if campo.tipo == "int":
            if isinstance(valor, float) and not valor.is_integer():
                raise ValueError
            resultado = int(valor)
        elif campo.tipo == "float":
            resultado = float(valor)
        elif campo.tipo == "datetime":
            resultado = valor if isinstance(valor, datetime) else datetime.fromisoformat(str(valor))
        elif campo.tipo == "date":
            if isinstance(valor, datetime):
                resultado = valor.date()
            else:
                resultado = valor if isinstance(valor, date) else date.fromisoformat(str(valor))
        else:
            resultado = str(valor).strip()
    except (ValueError, TypeError):
        raise ValidacionError(f"'{campo.nombre}' debe ser de tipo {campo.tipo}: {valor!r}") from None
    if campo.valores is not None and resultado not in campo.valores:
        raise ValidacionError(f"'{campo.nombre}' debe ser uno de {campo.valores}: {resultado!r}")
    if campo.minimo is not None and resultado < campo.minimo:
        raise ValidacionError(f"'{campo.nombre}' debe ser >= {campo.minimo}: {resultado!r}")
    return resultado


def serializar(valor):
    if valor is None:
        return ""
    if isinstance(valor, datetime):
        return valor.isoformat(timespec="seconds")
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, float) and valor == int(valor):
        return str(int(valor))
    return str(valor)


class BaseDatos:
    """Mantiene todas las tablas en memoria y las persiste en CSV tras cada cambio."""

    def __init__(self, carpeta):
        self.carpeta = Path(carpeta)
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self.tablas = TABLAS_POR_NOMBRE
        self.filas = {t.nombre: [] for t in TABLAS}
        self.cargar()

    def _ruta(self, nombre):
        return self.carpeta / self.tablas[nombre].archivo

    def cargar(self):
        for tabla in TABLAS:
            ruta = self._ruta(tabla.nombre)
            if not ruta.exists():
                self.guardar(tabla.nombre)
                continue
            with ruta.open(newline="", encoding="utf-8") as f:
                lector = csv.DictReader(f)
                faltantes = set(c.nombre for c in tabla.campos) - set(lector.fieldnames or [])
                if faltantes:
                    raise ValidacionError(f"{tabla.archivo}: faltan columnas {sorted(faltantes)}")
                for linea in lector:
                    self.filas[tabla.nombre].append(
                        {c.nombre: convertir(c, linea[c.nombre]) for c in tabla.campos})

    def guardar(self, nombre):
        tabla = self.tablas[nombre]
        with self._ruta(nombre).open("w", newline="", encoding="utf-8") as f:
            escritor = csv.DictWriter(f, fieldnames=[c.nombre for c in tabla.campos])
            escritor.writeheader()
            for fila in self.filas[nombre]:
                escritor.writerow({k: serializar(v) for k, v in fila.items()})

    @contextmanager
    def transaccion(self):
        """Si algo falla dentro del bloque, todas las tablas regresan a su estado previo (RN-04)."""
        copia = copy.deepcopy(self.filas)
        try:
            yield
        except Exception:
            self.filas = copia
            for tabla in TABLAS:
                self.guardar(tabla.nombre)
            raise
