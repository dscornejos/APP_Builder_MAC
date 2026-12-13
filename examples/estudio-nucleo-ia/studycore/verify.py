"""Gate de cero invención: cada ítem debe citar una frase que exista de verdad en la página indicada."""
from __future__ import annotations

import re
import unicodedata

from .extract import Page


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub(r"-\s*\n\s*", "", s)  # palabras cortadas con guion al final de línea
    s = re.sub(r"[^\w]+", " ", s)
    return " ".join(s.split())


def verify_items(items: list[dict], pages: list[Page]) -> tuple[list[dict], list[dict]]:
    """Devuelve (verificados, descartados). Si la cita está en otra página, corrige el número."""
    norm_pages = {p.number: _norm(p.text) for p in pages}
    ok, bad = [], []
    for it in items:
        q = _norm(it.get("quote", ""))
        if len(q.split()) < 3:
            bad.append({**it, "reason": "cita demasiado corta"})
            continue
        if q in norm_pages.get(it.get("page"), ""):
            ok.append({**it, "verified": True})
            continue
        found = [n for n, t in norm_pages.items() if q in t]
        if found:
            ok.append({**it, "page": found[0], "page_corrected_from": it.get("page"), "verified": True})
        else:
            bad.append({**it, "reason": "la cita no aparece en el PDF"})
    return ok, bad
