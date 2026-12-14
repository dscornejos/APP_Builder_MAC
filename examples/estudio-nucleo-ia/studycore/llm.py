"""Adaptador LLM. Única pieza que conoce al proveedor: cambiar de proveedor = reemplazar este archivo."""
from __future__ import annotations

import json
import os
from typing import Protocol


class LLMError(RuntimeError):
    pass


class LLM(Protocol):
    def complete_json(self, *, system: str, user: str, schema: dict, effort: str) -> dict: ...


DEFAULT_MODEL = "claude-opus-5-5"


class AnthropicLLM:
    """Claude vía SDK oficial. Credenciales: ANTHROPIC_API_KEY o perfil de `ant auth login`."""

    def __init__(self, model: str | None = None):
        import anthropic  # import diferido: los tests no lo necesitan

        self._anthropic = anthropic
        self.client = anthropic.Anthropic()
        self.model = model or os.environ.get("STUDY_LLM_MODEL") or DEFAULT_MODEL
        self.usage = {"input_tokens": 0, "output_tokens": 0, "calls": 0}

    def complete_json(self, *, system: str, user: str, schema: dict, effort: str) -> dict:
        a = self._anthropic
        kwargs = dict(
            model=self.model,
            max_tokens=16000,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
        )
        try:
            if self.model.startswith("claude-haiku"):
                # Haiku no tiene fallback del lado del servidor.
                resp = self.client.messages.create(**kwargs)
            else:
                # Si el modelo rechaza por política, la API reintenta en un modelo de respaldo.
                resp = self.client.beta.messages.create(
                    betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs
                )
        except a.AuthenticationError as e:
            raise LLMError("Credencial inválida o ausente: ejecuta `ant auth login` o define ANTHROPIC_API_KEY.") from e
        except a.RateLimitError as e:
            raise LLMError("Límite de uso alcanzado; reintenta en unos minutos.") from e
        except a.APIStatusError as e:
            raise LLMError(f"Error de la API ({e.status_code}): {e.message}") from e
        except a.APIConnectionError as e:
            raise LLMError("Sin conexión con la API.") from e

        self.usage["calls"] += 1
        self.usage["input_tokens"] += resp.usage.input_tokens
        self.usage["output_tokens"] += resp.usage.output_tokens
        if resp.stop_reason == "refusal":
            raise LLMError("El modelo rechazó la solicitud.")
        if resp.stop_reason == "max_tokens":
            raise LLMError("Respuesta cortada por max_tokens; reduce el tamaño del bloque de páginas.")
        text = next((b.text for b in resp.content if b.type == "text"), None)
        if text is None:
            raise LLMError("Respuesta sin texto.")
        return json.loads(text)
