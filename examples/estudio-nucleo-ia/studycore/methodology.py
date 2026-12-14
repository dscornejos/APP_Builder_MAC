"""Tabla determinista dominio -> metodología de estudio.

La IA solo clasifica el dominio; la metodología sale de esta tabla (auditable y testeable).
Base de evidencia: ver README.md, sección "Fuentes".
"""
from __future__ import annotations

from dataclasses import dataclass, field

DOMAINS = [
    "medicina_salud",
    "matematica",
    "ciencias_exactas",  # física, química, ingeniería
    "programacion",
    "idiomas",
    "derecho_humanidades",  # derecho, historia, filosofía, ciencias sociales
    "general",
]


@dataclass(frozen=True)
class Methodology:
    id: str
    name: str
    techniques: list[str]
    why: str
    flashcard_share: float  # fracción aproximada de flashcards vs ejercicios
    exercise_types: list[str] = field(default_factory=list)


TABLE: dict[str, Methodology] = {
    "medicina_salud": Methodology(
        id="recuerdo-activo-casos",
        name="Recuerdo activo + repetición espaciada + casos clínicos",
        techniques=["práctica de recuperación", "repetición espaciada", "viñetas clínicas tipo examen"],
        why="Mucho contenido factual que se olvida rápido; los exámenes suelen ser casos con opción múltiple.",
        flashcard_share=0.6,
        exercise_types=["caso_clinico", "opcion_multiple"],
    ),
    "matematica": Methodology(
        id="ejemplos-resueltos-intercalado",
        name="Ejemplos resueltos + práctica intercalada",
        techniques=["ejemplos resueltos con andamiaje que se retira", "práctica intercalada de tipos de problema", "pocas tarjetas: definiciones y teoremas"],
        why="Se aprende resolviendo; mezclar tipos de problema entrena a elegir el método correcto.",
        flashcard_share=0.25,
        exercise_types=["problema", "demostracion_corta"],
    ),
    "ciencias_exactas": Methodology(
        id="ejemplos-resueltos-conceptos",
        name="Ejemplos resueltos + tarjetas de conceptos y fórmulas",
        techniques=["ejemplos resueltos", "práctica intercalada", "recuperación de fórmulas y unidades"],
        why="Combina comprensión conceptual con aplicación numérica.",
        flashcard_share=0.35,
        exercise_types=["problema", "opcion_multiple"],
    ),
    "programacion": Methodology(
        id="practica-deliberada-codigo",
        name="Práctica deliberada con código",
        techniques=["predecir la salida", "completar o corregir código", "tarjetas de sintaxis y conceptos"],
        why="La habilidad se construye escribiendo y leyendo código, no releyendo.",
        flashcard_share=0.3,
        exercise_types=["predecir_salida", "problema"],
    ),
    "idiomas": Methodology(
        id="repeticion-espaciada-cloze",
        name="Repetición espaciada con huecos (cloze)",
        techniques=["vocabulario en contexto", "frases con huecos", "repetición espaciada"],
        why="Vocabulario y estructuras se consolidan con recuperación frecuente y espaciada.",
        flashcard_share=0.7,
        exercise_types=["completar_hueco", "traduccion"],
    ),
    "derecho_humanidades": Methodology(
        id="elaboracion-feynman",
        name="Interrogación elaborativa + técnica Feynman + análisis de casos",
        techniques=["preguntas de por qué/cómo", "explicar con palabras propias", "análisis de casos o fuentes"],
        why="Importa conectar ideas y argumentar, no solo memorizar.",
        flashcard_share=0.4,
        exercise_types=["respuesta_abierta", "analisis_caso"],
    ),
    "general": Methodology(
        id="recuerdo-activo-general",
        name="Recuerdo activo + repetición espaciada",
        techniques=["práctica de recuperación", "repetición espaciada"],
        why="Las dos técnicas con mayor evidencia general cuando no se distingue la materia.",
        flashcard_share=0.5,
        exercise_types=["opcion_multiple", "respuesta_abierta"],
    ),
}

assert set(TABLE) == set(DOMAINS)

MIN_CONFIDENCE = 0.6


def choose(domain: str, confidence: float) -> Methodology:
    """Baja confianza o dominio desconocido -> metodología general (fallback seguro)."""
    if confidence < MIN_CONFIDENCE or domain not in TABLE:
        return TABLE["general"]
    return TABLE[domain]
