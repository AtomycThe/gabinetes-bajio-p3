# Proyecto Final — Gabinetes Eléctricos del Bajío + Rutas del Bajío

Sistema integrado (P1 + P2 + P3) de la materia **Análisis de Procesos de la Industria**.
Universidad La Salle Bajío · Ingeniería en Software y Sistemas Computacionales · 3.er semestre · Ago–Dic 2026.
Docente: MCC. Eugenio Salvador Martínez Velazquez.

## Equipo

| Integrante | Rol |
|---|---|
| Cristian Jafet Padilla Servin | Arquitecto |
| Luis Gabriel Almaraz Sanchez | Desarrollador CRUD |
| Rodolfo Edmundo Sandoval Rodriguez | Encargado de Pruebas |
| Emilio Humberto Rodríguez Barrón | Documentador / Anexo IA |

## Código

| Archivo | Contenido |
|---|---|
| `gabinetes_bajio/esquemas.py` | Entidades, columnas de cada CSV, tipos y llaves foráneas |
| `gabinetes_bajio/estados.py` | Máquinas de estado |
| `gabinetes_bajio/base_datos.py` | Persistencia en CSV y transacciones (todo o nada) |
| `gabinetes_bajio/gestor.py` | CRUD genérico con validaciones |
| `gabinetes_bajio/gestores.py` | Reglas de inventario (P1), pedidos (P2) y producción (P3) |
| `gabinetes_bajio/planificacion.py` | Tiempo estimado de la línea y cronograma |
| `gabinetes_bajio/operaciones.py` | Puntos de integración entre módulos |
| `gabinetes_bajio/excepciones.py` | Excepciones propias |
| `gabinetes_bajio/datos_semilla.py` | Datos iniciales |
| `demo.py` | Corrida de punta a punta |
| `tests/` | Suite de pruebas (ver abajo) |

## Cómo ejecutar

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -v          # suite de pruebas
python demo.py     # corrida de punta a punta; los CSV quedan en datos_demo/
```

## Pruebas

| Carpeta | Nivel | Qué prueba |
|---|---|---|
| `tests/unitarias/` | Unitaria | Partición de equivalencia, valores límite y transición de estados |
| `tests/integracion/` | Integración | Tablas de decisión, los 4 puntos de integración y persistencia en CSV |
| `tests/sistema/` | Sistema | Ejecuta `demo.py` completo y revisa su salida |
| `tests/disenados/` | Diseñado | Casos para lo que aún no está programado (salen como `xfailed`) |
| `tests/test_crud.py` | Humo | Pruebas originales del CRUD |

```bash
pytest -v                 # toda la suite; el encabezado muestra fecha y hora de ejecución
pytest -m unitaria        # solo un nivel: unitaria, integracion, sistema, disenado o humo
pytest --matriz           # agrega la matriz de trazabilidad (regla -> casos -> resultado)
```

Con `--matriz` también se guardan `reporte_pruebas/matriz_trazabilidad.csv` y `reporte_pruebas/resultados.csv`.
