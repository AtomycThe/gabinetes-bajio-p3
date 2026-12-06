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

| Parcial | Módulo | Carpeta |
|---|---|---|
| P1 | Inventario de materia prima | `src/inventario/` |
| P2 | Pedidos y logística (Rutas del Bajío) | `src/pedidos/` |
| P3 | Producción y calidad | `src/produccion/` |
| — | Puntos de integración entre módulos | `src/integracion/` |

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
pytest -v
```

## Estructura del repositorio

```
src/            Código del sistema integrado (un paquete por módulo)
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
