# Cómo trabajar en este repositorio

## Ramas

- `main` siempre contiene una versión que pasa `pytest`.
- Cada integrante trabaja en una rama de su rol, por ejemplo `arquitecto/diagrama-proceso`, `crud/inventario`, `pruebas/matriz-trazabilidad`, `docs/capitulo-4`.
- Los cambios entran a `main` por pull request revisado por otro rol (la misma revisión cruzada que pide la guía).

## Commits

- Mensajes en español, en presente y que digan qué cambió: `inventario: valida stock mínimo al retirar`.
- Un commit por cambio lógico; el historial es evidencia del Anexo C y del Capítulo 4.3.
- El último commit de la entrega lleva exactamente el mensaje `v-p3 - entrega final`.

## Nombres unificados

Antes de redactar, el equipo fija en `docs/glosario.md` los nombres de entidades, estados, archivos CSV y columnas. El código, la documentación y las diapositivas usan esos mismos nombres.

## Evidencias

- Las capturas de `pytest` y de corridas van en `evidencias/` con la fecha en el nombre: `2026-12-07_pytest_suite.png`.
- Ninguna cifra de pruebas se escribe en la documentación sin su captura.

## Uso de IA

Todo uso de IA (amarillo o verde del semáforo) se registra en `anexos/A_declaracion_IA/registro_prompts.md` en el momento, con su captura en `capturas_prompts/`.
