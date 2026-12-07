"""Gestor generico: CRUD con validacion de tipos, llaves foraneas y maquinas de estado."""
import re

from .estados import ESTADO_INICIAL, TRANSICIONES
from .excepciones import (IntegridadReferencialError, RegistroDuplicadoError,
                          RegistroNoEncontradoError, TransicionInvalidaError, ValidacionError)
from .base_datos import convertir


class Gestor:
    def __init__(self, bd, entidad):
        self.bd = bd
        self.tabla = bd.tablas[entidad]

    # ---------- utilidades internas ----------
    def _filas(self):
        return self.bd.filas[self.tabla.nombre]

    def _buscar(self, pk):
        for fila in self._filas():
            if fila[self.tabla.pk] == pk:
                return fila
        raise RegistroNoEncontradoError(f"{self.tabla.nombre} '{pk}' no existe")

    def _siguiente_id(self):
        t = self.tabla
        patron = re.compile(rf"^{re.escape(t.prefijo)}(\d+)$")
        numeros = [int(m.group(1)) for f in self._filas() if (m := patron.match(f[t.pk]))]
        return f"{t.prefijo}{(max(numeros) + 1 if numeros else 1):0{t.ancho}d}"

    def _validar(self, datos):
        t = self.tabla
        desconocidos = set(datos) - {c.nombre for c in t.campos}
        if desconocidos:
            raise ValidacionError(f"{t.nombre}: campos desconocidos {sorted(desconocidos)}")
        fila = {}
        for campo in t.campos:
            valor = convertir(campo, datos.get(campo.nombre))
            if valor is not None and campo.fk:
                destino = self.bd.tablas[campo.fk]
                if not any(f[destino.pk] == valor for f in self.bd.filas[campo.fk]):
                    raise IntegridadReferencialError(
                        f"{t.nombre}.{campo.nombre}: {campo.fk} '{valor}' no existe")
            fila[campo.nombre] = valor
        self.validar_negocio(fila)
        return fila

    # ---------- ganchos para reglas propias de cada entidad ----------
    def validar_negocio(self, fila):
        """Reglas entre campos (se sobreescribe en gestores especificos)."""

    # ---------- CRUD ----------
    def crear(self, **datos):
        t = self.tabla
        if not datos.get(t.pk):
            if t.prefijo is None:
                raise ValidacionError(f"{t.nombre}: '{t.pk}' es obligatorio")
            datos[t.pk] = self._siguiente_id()
        if t.nombre in ESTADO_INICIAL:
            datos.setdefault("estado", ESTADO_INICIAL[t.nombre])
            if datos["estado"] != ESTADO_INICIAL[t.nombre]:
                raise TransicionInvalidaError(
                    f"{t.nombre} debe crearse en estado '{ESTADO_INICIAL[t.nombre]}'")
        fila = self._validar(datos)
        if any(f[t.pk] == fila[t.pk] for f in self._filas()):
            raise RegistroDuplicadoError(f"{t.nombre} '{fila[t.pk]}' ya existe")
        self._filas().append(fila)
        self.bd.guardar(t.nombre)
        return dict(fila)

    def obtener(self, pk):
        return dict(self._buscar(pk))

    def listar(self, **filtros):
        return [dict(f) for f in self._filas() if all(f.get(k) == v for k, v in filtros.items())]

    def actualizar(self, pk, **cambios):
        t = self.tabla
        if t.pk in cambios and cambios[t.pk] != pk:
            raise ValidacionError(f"{t.nombre}: la llave primaria no se puede modificar")
        actual = self._buscar(pk)
        nueva = self._validar({**actual, **cambios})
        if nueva.get("estado") != actual.get("estado") and t.nombre in TRANSICIONES:
            permitidos = TRANSICIONES[t.nombre][actual["estado"]]
            if nueva["estado"] not in permitidos:
                raise TransicionInvalidaError(
                    f"{t.nombre} '{pk}': {actual['estado']} -> {nueva['estado']} no permitido "
                    f"(permitidos: {sorted(permitidos) or 'ninguno'})")
        actual.update(nueva)
        self.bd.guardar(t.nombre)
        return dict(actual)

    def eliminar(self, pk):
        t = self.tabla
        fila = self._buscar(pk)
        for otra in self.bd.tablas.values():
            for campo in otra.campos:
                if campo.fk == t.nombre and any(
                        f[campo.nombre] == pk for f in self.bd.filas[otra.nombre]):
                    raise IntegridadReferencialError(
                        f"{t.nombre} '{pk}' esta referenciado por {otra.nombre}.{campo.nombre}")
        self._filas().remove(fila)
        self.bd.guardar(t.nombre)
