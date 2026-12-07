"""Prueba de sistema: ejecuta demo.py completo, como lo haria un usuario, y revisa su salida."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from gabinetes_bajio.esquemas import TABLAS

RAIZ = Path(__file__).resolve().parents[2]

pytestmark = [pytest.mark.tecnica("caso_de_uso"),
              pytest.mark.regla("PI-1", "PI-2", "PI-3", "PI-4", "PER")]


@pytest.fixture(scope="module")
def corrida(tmp_path_factory):
    carpeta = tmp_path_factory.mktemp("corrida")
    entorno = {**os.environ, "PYTHONPATH": str(RAIZ)}
    proceso = subprocess.run([sys.executable, str(RAIZ / "demo.py")], cwd=carpeta, env=entorno,
                             capture_output=True, text=True, timeout=60)
    return proceso, carpeta


def test_la_demo_termina_sin_errores(corrida):
    proceso, _ = corrida
    assert proceso.returncode == 0, proceso.stderr


@pytest.mark.parametrize("linea", [
    "T(1) = 58",
    "T(20) = 324",
    "Inventario sin cambios: True",
    "Despacho: en_curso",
    "Entrega: completado",
    "Transicion indebida: TransicionInvalidaError",
])
def test_la_salida_muestra_cada_paso(corrida, linea):
    assert linea in corrida[0].stdout


def test_la_demo_deja_un_csv_por_entidad(corrida):
    _, carpeta = corrida
    assert {p.name for p in (carpeta / "datos_demo").glob("*.csv")} == {t.archivo for t in TABLAS}
