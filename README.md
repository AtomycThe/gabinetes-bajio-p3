# Proyecto Final — Gabinetes Eléctricos del Bajío + Rutas del Bajío

Sistema integrado (P1 + P2 + P3) de la materia **Análisis de Procesos de la Industria**.
Universidad La Salle Bajío · Ingeniería en Software y Sistemas Computacionales · 3.er semestre · Ago–Dic 2026.
Docente: MCC. Eugenio Salvador Martínez Velazquez.

**Entrega:** martes 8 de diciembre de 2026, antes del inicio de la clase.

## Equipo

| Integrante | Rol | Usuario de GitHub |
|---|---|---|
| _(nombre)_ | Arquitecto | |
| _(nombre)_ | Desarrollador CRUD | |
| _(nombre)_ | Encargado de Pruebas | |
| _(nombre)_ | Documentador / Anexo IA | |
| _(nombre)_ | Relevo (solo equipos de 5) | |

## Módulos

Todo el sistema vive en el paquete `gabinetes_bajio/`:

| Archivo | Contenido |
|---|---|
| `esquemas.py` | Entidades, columnas de cada CSV, tipos y llaves foráneas |
| `estados.py` | Máquinas de estado |
| `base_datos.py` | Persistencia en CSV y transacciones (todo o nada) |
| `gestor.py` | CRUD genérico con validaciones |
| `gestores.py` | Reglas propias de inventario (P1), pedidos (P2) y producción (P3) |
| `planificacion.py` | Tiempo estimado de la línea y cronograma |
| `operaciones.py` | Los puntos de integración entre módulos |
| `excepciones.py` | Excepciones propias |
| `datos_semilla.py` | Datos iniciales |

Puntos de integración que el sistema debe cubrir:

1. Pedido → orden de producción (`id_pedido`, o sin pedido para inventario).
2. Orden → inventario (descuento por lista de materiales, todo o nada).
3. Línea de ensamblaje → capacidad (tiempo de ciclo y cuello de botella).
4. Gabinete terminado → pedido → ruta.

## Estado de implementación

Se actualiza conforme avanza el proyecto. Valores permitidos: **Implementado y probado**, **Implementado sin pruebas**, **Diseñado**, **Pendiente**.

| Módulo | Estado | Evidencia |
|---|---|---|
| Inventario (P1) | Pendiente | |
| Pedidos y logística (P2) | Pendiente | |
| Producción: estaciones de la línea | Pendiente | |
| Producción: órdenes y lista de materiales | Pendiente | |
| Producción: liberación todo o nada | Pendiente | |
| Análisis de cuellos de botella | Pendiente | |
| Suite de pruebas | Pendiente | |

## Cómo ejecutar

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -v          # suite de pruebas
python demo.py     # corrida de punta a punta; los CSV quedan en datos_demo/
```

## Estructura del repositorio

```
gabinetes_bajio/  Código del sistema integrado
demo.py         Demostración de punta a punta
data/           Archivos CSV del sistema
tests/          Suite de pytest
aportes/        Código y documentos de P1 y P2 que trae cada integrante (sin modificar)
evidencias/     Anexo B: capturas de pytest y de corridas, con fecha visible
docs/           Documentación técnica, diagramas, glosario y diapositivas
anexos/         Anexo A (Declaración de Uso de IA) y Anexo D (actas y bitácoras)
BITACORA.md     Registro de sesiones de trabajo del equipo
```

## Entregables

- [ ] `Equipo<N>_P3_DocumentacionTecnica.pdf` → `docs/documentacion/`
- [ ] `Equipo<N>_P3_Presentacion.pdf` → `docs/presentacion/`
- [ ] Profesor agregado al repositorio con permiso de lectura
- [ ] Commit final con el mensaje `v-p3 - entrega final`
