---
type: Reference
title: Núcleo IA de estudio (prototipo)
description: Prototipo que convierte un PDF en materia, metodología, flashcards y ejercicios con cita de página verificada.
tags: [ejemplo, ia, estudio, prototipo]
status: draft
generated: { by: claude-code/web, at: 2026-12-13T16:00:00Z }
stale_after: 2027-03-13T00:00:00Z
sources:
  - id: dunlosky-2013
    resource: https://doi.org/10.1177/1529100612453266
    title: Dunlosky et al. (2013) — Improving Students' Learning With Effective Learning Techniques
  - id: anthropic-pricing
    resource: https://platform.claude.com/docs/en/about-claude/pricing
    title: Claude Platform Docs — Pricing
---

# Núcleo IA de estudio (prototipo)

Ceremonia **prototipo**. Valida el corazón de la app de estudio antes de construir la web:

1. **Extrae** el texto de un PDF página por página.
2. **Clasifica** la materia y el dominio con el modelo (muestra de las primeras páginas).
3. **Elige la metodología** con una tabla fija dominio → metodología (`studycore/methodology.py`), no con el modelo:
   así es auditable y se puede corregir sin tocar prompts.
4. **Genera** flashcards y ejercicios por bloques de páginas. Si el material ya trae un ejercicio o una pregunta de
   examen, la copia como `extraido`; si la crea, la marca `inspirado`.
5. **Verifica** cada ítem: su cita literal tiene que aparecer en la página indicada. Si está en otra página, corrige el
   número; si no está en el PDF, descarta el ítem (gate de cero invención).

| Dominio | Metodología |
|---|---|
| Medicina y salud | Recuerdo activo + repetición espaciada + casos clínicos |
| Matemática | Ejemplos resueltos + práctica intercalada |
| Física, química, ingeniería | Ejemplos resueltos + tarjetas de conceptos y fórmulas |
| Programación | Práctica deliberada con código |
| Idiomas | Repetición espaciada con huecos (cloze) |
| Derecho y humanidades | Interrogación elaborativa + Feynman + análisis de casos |
| Otro, o confianza < 0.6 | Recuerdo activo + repetición espaciada |

La práctica de recuperación y la práctica distribuida son las dos técnicas de "alta utilidad" en la revisión de
Dunlosky et al.[^dunlosky-2013]; el resto de la tabla es criterio de diseño (no-verificado con evals todavía).

## Uso

```bash
pip install -r requirements.txt
ant auth login            # o define ANTHROPIC_API_KEY
python samples/make_sample_pdf.py               # crea dos PDFs de ejemplo
python -m studycore samples/farmacologia.pdf --dry-run   # páginas, bloques y tokens estimados; no llama al modelo
python -m studycore mi_libro.pdf --out out/              # escribe out/mi_libro.study.md y .json
```

Opciones: `--model claude-haiku-5-5` (más barato), `--max-chunks N` (tope de bloques de ~24k caracteres, por defecto 5),
`--items-per-chunk N`, `--json`.

## Costo estimado por PDF

Estimado, no medido: con el tope por defecto (5 bloques ≈ 30k tokens de entrada) y ~4k tokens de salida por bloque,
Claude Opus 5.5 ($4/$20 por Mtok)[^anthropic-pricing] cuesta del orden de $0.50 por PDF; Claude Haiku 5.5
($0.10/$0.50) del orden de $0.01. El CLI registra el consumo real en `usage` del JSON de salida.

## Límites conocidos del prototipo

- PDFs escaneados (sin capa de texto): error claro, sin OCR todavía.
- Libros largos: solo los primeros `--max-chunks` bloques; lo omitido se reporta en `stats.chunks_skipped`.
- Fórmulas complejas: la extracción de texto de PDF pierde notación (subíndices, fracciones); para matemática
  avanzada convendrá enviar el PDF como documento al modelo en vez de texto plano.
- Sin web ni base de datos: solo CLI. Sin datos personales: no subas exámenes con nombres de alumnos.

## Pruebas

`pytest tests` usa un modelo simulado (sin red ni costo): extracción por página, ruteo de metodología y su fallback,
verificación de citas (correcta, página corregida, inventada), pipeline completo, PDF sin texto y CLI.

[^dunlosky-2013]: Dunlosky et al. (2013) — Improving Students' Learning With Effective Learning Techniques
[^anthropic-pricing]: Claude Platform Docs — Pricing
