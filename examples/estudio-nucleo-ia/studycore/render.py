"""Paquete de estudio en Markdown legible."""
from __future__ import annotations


def to_markdown(pack: dict, source_name: str) -> str:
    c, m = pack["classification"], pack["methodology"]
    out = [
        f"# Paquete de estudio: {c['subject']}",
        "",
        f"Fuente: `{source_name}` · Nivel: {c['level']} · Tipo de material: {c['material_type']} · "
        f"Confianza de la clasificación: {c['confidence']:.2f}",
        "",
        f"## Metodología recomendada: {m['name']}",
        "",
        m["why"],
        "",
        *[f"- {t}" for t in m["techniques"]],
        "",
        f"## Flashcards ({len(pack['flashcards'])})",
        "",
    ]
    for i, f in enumerate(pack["flashcards"], 1):
        out += [f"{i}. **{f['front']}**", f"   - {f['back']}", f"   - _p. {f['page']}: \"{f['quote']}\"_", ""]
    out += [f"## Ejercicios ({len(pack['exercises'])})", ""]
    for i, e in enumerate(pack["exercises"], 1):
        tag = "del material" if e["origin"] == "extraido" else "nuevo, basado en el material"
        out += [f"### {i}. {e['type']} ({tag}, p. {e['page']})", "", e["statement"], ""]
        out += [f"- {chr(97 + j)}) {o}" for j, o in enumerate(e["options"])]
        out += ["", f"<details><summary>Respuesta</summary>\n\n{e['answer']}\n\n{e['explanation']}\n\n"
                f"_Fuente p. {e['page']}: \"{e['quote']}\"_\n</details>", ""]
    s = pack["stats"]
    out += ["## Control de calidad", "",
            f"- Páginas: {s['pages']}; sin texto (requieren OCR): {s['pages_without_text'] or 'ninguna'}",
            f"- Bloques procesados: {s['chunks_processed']}; omitidos por límite: {s['chunks_skipped']}",
            f"- Ítems descartados por no tener cita verificable: {len(pack['discarded_without_source'])}", ""]
    return "\n".join(out)
