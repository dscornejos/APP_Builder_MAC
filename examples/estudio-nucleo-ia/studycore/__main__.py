"""CLI: python -m studycore material.pdf [--out carpeta] [--dry-run] [--json]"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .extract import chunk_pages, extract_pages
from .render import to_markdown


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="studycore", description=__doc__)
    ap.add_argument("pdf", type=Path)
    ap.add_argument("--out", type=Path, default=Path("out"))
    ap.add_argument("--items-per-chunk", type=int, default=10)
    ap.add_argument("--max-chunks", type=int, default=5, help="tope de bloques (~24k caracteres c/u) para acotar costo")
    ap.add_argument("--model", default=None)
    ap.add_argument("--dry-run", action="store_true", help="solo extrae y estima; no llama al modelo")
    ap.add_argument("--json", action="store_true", help="salida resumida en JSON por stdout")
    a = ap.parse_args(argv)

    if not a.pdf.is_file():
        print(f"No existe el archivo: {a.pdf}", file=sys.stderr)
        return 2
    pages = extract_pages(a.pdf)
    chunks = chunk_pages(pages)
    chars = sum(len(p.text) for p in pages)
    if a.dry_run:
        summary = {
            "pages": len(pages),
            "pages_without_text": [p.number for p in pages if p.empty],
            "chunks": len(chunks),
            "chunks_to_process": min(len(chunks), a.max_chunks),
            "approx_input_tokens": chars // 4,  # estimado grueso (≈4 caracteres/token), no medido
        }
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    from .generate import build_study_pack
    from .llm import AnthropicLLM, LLMError

    try:
        llm = AnthropicLLM(model=a.model)
        pack = build_study_pack(llm, pages, items_per_chunk=a.items_per_chunk, max_chunks=a.max_chunks)
    except (LLMError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    pack["usage"] = {"model": llm.model, **llm.usage}

    a.out.mkdir(parents=True, exist_ok=True)
    stem = a.pdf.stem
    (a.out / f"{stem}.study.json").write_text(json.dumps(pack, ensure_ascii=False, indent=2), encoding="utf-8")
    (a.out / f"{stem}.study.md").write_text(to_markdown(pack, a.pdf.name), encoding="utf-8")
    summary = {
        "subject": pack["classification"]["subject"],
        "methodology": pack["methodology"]["name"],
        "flashcards": len(pack["flashcards"]),
        "exercises": len(pack["exercises"]),
        "discarded": len(pack["discarded_without_source"]),
        "usage": pack["usage"],
        "files": [str(a.out / f"{stem}.study.md"), str(a.out / f"{stem}.study.json")],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2) if a.json else
          f"{summary['subject']} → {summary['methodology']}: {summary['flashcards']} flashcards, "
          f"{summary['exercises']} ejercicios ({summary['discarded']} descartados). Archivos en {a.out}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
