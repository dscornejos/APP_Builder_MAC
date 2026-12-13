import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "samples"))

from make_sample_pdf import CALCULO, FARMACOLOGIA, write_pdf  # noqa: E402
from studycore import methodology as meth  # noqa: E402
from studycore.__main__ import main  # noqa: E402
from studycore.extract import Page, chunk_pages, extract_pages  # noqa: E402
from studycore.generate import build_study_pack  # noqa: E402
from studycore.verify import verify_items  # noqa: E402


class FakeLLM:
    """Simula al modelo: clasifica según palabras clave y devuelve ítems con citas buenas y malas."""

    def __init__(self):
        self.calls = []
        self.usage = {"calls": 0}
        self.model = "fake"

    def complete_json(self, *, system, user, schema, effort):
        self.calls.append({"system": system, "user": user, "effort": effort})
        self.usage["calls"] += 1
        if "domain" in schema["properties"]:
            med = "betabloqueante" in user
            return {"subject": "Farmacología" if med else "Cálculo", "domain": "medicina_salud" if med else "matematica",
                    "level": "universitario", "material_type": "mixto", "confidence": 0.9, "rationale": "x"}
        return {
            "flashcards": [
                {"front": "¿Qué bloquea el propranolol?", "back": "beta1 y beta2", "page": 1,
                 "quote": "El propranolol es un betabloqueante no selectivo"},
                {"front": "Inventada", "back": "x", "page": 1, "quote": "esta frase no existe en el documento"},
                {"front": "Página equivocada", "back": "asma", "page": 1,
                 "quote": "contraindicados en asma bronquial grave"},
            ],
            "exercises": [
                {"type": "opcion_multiple", "origin": "extraido", "statement": "Paciente asmático...",
                 "options": ["propranolol", "metoprolol", "nadolol", "timolol"], "answer": "b",
                 "explanation": "cardioselectivo", "page": 2, "quote": "Paciente asmático con hipertensión"},
            ],
        }


@pytest.fixture
def pdfs(tmp_path):
    write_pdf(tmp_path / "farmacologia.pdf", FARMACOLOGIA)
    write_pdf(tmp_path / "calculo.pdf", CALCULO)
    write_pdf(tmp_path / "vacio.pdf", [[], []])
    return tmp_path


def test_extract_pages_numbered_from_one(pdfs):
    pages = extract_pages(pdfs / "farmacologia.pdf")
    assert [p.number for p in pages] == [1, 2]
    assert "propranolol" in pages[0].text and "asmático" in pages[1].text


def test_chunking_never_splits_pages_and_skips_empty():
    pages = [Page(1, "a" * 30), Page(2, ""), Page(3, "b" * 30), Page(4, "c" * 30)]
    chunks = chunk_pages(pages, max_chars=60)
    assert [[p.number for p in c] for c in chunks] == [[1, 3], [4]]


def test_methodology_routing_and_low_confidence_fallback():
    assert meth.choose("medicina_salud", 0.9).id == "recuerdo-activo-casos"
    assert meth.choose("matematica", 0.9).id == "ejemplos-resueltos-intercalado"
    assert meth.choose("matematica", 0.3).id == "recuerdo-activo-general"
    assert meth.choose("astrologia", 0.99).id == "recuerdo-activo-general"


def test_verify_keeps_corrects_and_discards(pdfs):
    pages = extract_pages(pdfs / "farmacologia.pdf")
    ok, bad = verify_items(FakeLLM().complete_json(system="", user="", schema={"properties": {}}, effort="")["flashcards"], pages)
    assert len(ok) == 2 and len(bad) == 1
    corrected = [i for i in ok if i.get("page_corrected_from")]
    assert corrected and corrected[0]["page"] == 2
    assert bad[0]["reason"] == "la cita no aparece en el PDF"


def test_pipeline_end_to_end_medicine(pdfs):
    llm = FakeLLM()
    pack = build_study_pack(llm, extract_pages(pdfs / "farmacologia.pdf"))
    assert pack["methodology"]["id"] == "recuerdo-activo-casos"
    assert len(pack["flashcards"]) == 2 and len(pack["exercises"]) == 1
    assert pack["exercises"][0]["origin"] == "extraido" and pack["exercises"][0]["page"] == 2
    assert len(pack["discarded_without_source"]) == 1
    # el material va como datos y el sistema lo advierte (defensa contra prompt injection)
    assert all("ignóralas" in c["system"] for c in llm.calls)
    assert [c["effort"] for c in llm.calls] == ["low", "medium"]


def test_pipeline_routes_math(pdfs):
    pack = build_study_pack(FakeLLM(), extract_pages(pdfs / "calculo.pdf"))
    assert pack["methodology"]["id"] == "ejemplos-resueltos-intercalado"


def test_scanned_pdf_is_a_clear_error(pdfs):
    with pytest.raises(ValueError, match="OCR"):
        build_study_pack(FakeLLM(), extract_pages(pdfs / "vacio.pdf"))


def test_cli_dry_run_and_full_run(pdfs, tmp_path, capsys, monkeypatch):
    assert main([str(pdfs / "farmacologia.pdf"), "--dry-run"]) == 0
    assert json.loads(capsys.readouterr().out)["pages"] == 2

    import studycore.llm as llm_mod
    monkeypatch.setattr(llm_mod, "AnthropicLLM", lambda model=None: FakeLLM())
    out = tmp_path / "out"
    assert main([str(pdfs / "farmacologia.pdf"), "--out", str(out), "--json"]) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["flashcards"] == 2 and summary["exercises"] == 1
    md = (out / "farmacologia.study.md").read_text(encoding="utf-8")
    assert "Metodología recomendada" in md and "p. 2" in md


def test_cli_missing_file(capsys):
    assert main(["no-existe.pdf"]) == 2
