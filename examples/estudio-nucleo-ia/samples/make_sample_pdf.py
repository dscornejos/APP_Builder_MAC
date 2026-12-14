"""Genera PDFs de ejemplo sin dependencias (texto Helvetica, codificación WinAnsi).

Uso: python samples/make_sample_pdf.py  -> samples/farmacologia.pdf y samples/calculo.pdf
"""
from __future__ import annotations

import sys
from pathlib import Path


def write_pdf(path: Path, pages: list[list[str]]) -> None:
    objs: list[bytes] = []
    n_pages = len(pages)
    font_id = 3 + 2 * n_pages
    kids = " ".join(f"{3 + 2 * i} 0 R" for i in range(n_pages))
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {n_pages} >>".encode())
    for i, lines in enumerate(pages):
        content_id = 4 + 2 * i
        objs.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 {font_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>".encode()
        )
        ops = ["BT", "/F1 11 Tf", "14 TL", "50 800 Td"]
        for line in lines:
            esc = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            ops.append(f"({esc}) Tj T*")
        ops.append("ET")
        stream = "\n".join(ops).encode("cp1252")
        objs.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    path.write_bytes(bytes(out))


FARMACOLOGIA = [
    ["Farmacología cardiovascular - Capítulo 3: Betabloqueantes",
     "Los betabloqueantes antagonizan los receptores adrenérgicos beta.",
     "El propranolol es un betabloqueante no selectivo que bloquea receptores beta1 y beta2.",
     "El metoprolol y el atenolol son cardioselectivos: actúan principalmente sobre beta1.",
     "Efectos: disminuyen la frecuencia cardiaca y la contractilidad del miocardio."],
    ["Indicaciones y contraindicaciones",
     "Indicados en hipertensión arterial, angina estable y prevención secundaria tras infarto.",
     "Están contraindicados en asma bronquial grave, sobre todo los no selectivos.",
     "La bradicardia sinusal marcada y el bloqueo AV de segundo grado son contraindicaciones.",
     "Pregunta de examen 2023: Paciente asmático con hipertensión. ¿Qué betabloqueante",
     "sería el menos desaconsejado? a) propranolol b) metoprolol c) nadolol d) timolol"],
]

CALCULO = [
    ["Cálculo I - Tema 4: Derivadas",
     "La derivada de f en x se define como el límite de (f(x+h) - f(x))/h cuando h tiende a 0.",
     "Regla de la cadena: la derivada de f(g(x)) es f'(g(x)) por g'(x).",
     "Ejemplo resuelto: si f(x) = sen(x^2), entonces f'(x) = 2x cos(x^2)."],
    ["Ejercicios propuestos",
     "Ejercicio 4.1: Calcule la derivada de h(x) = (3x + 1)^5.",
     "Ejercicio 4.2: Halle la recta tangente a y = x^3 en el punto x = 1.",
     "La regla del producto establece que (fg)' = f'g + fg'."],
]

if __name__ == "__main__":
    here = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
    write_pdf(here / "farmacologia.pdf", FARMACOLOGIA)
    write_pdf(here / "calculo.pdf", CALCULO)
    print(f"PDFs escritos en {here}")
