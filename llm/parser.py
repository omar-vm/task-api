import json
import re
from datetime import datetime, timezone
from pathlib import Path
from llm.schema import EnrichmentResponse

# Resuelve la ruta absoluta hacia logs/quarantine.jsonl desde la raíz del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent
QUARANTINE_FILE = BASE_DIR / "logs" / "quarantine.jsonl"


def strip_markdown_fences(raw_text: str) -> str:
    """Elimina bloques ```json ... ``` o ``` ... ``` si el modelo los agrega."""
    cleaned = raw_text.strip()
    match = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else cleaned


def parse_and_validate(raw_text: str) -> EnrichmentResponse:
    """Limpia Markdown, parsea el JSON y valida contra el esquema Pydantic."""
    cleaned = strip_markdown_fences(raw_text)
    data = json.loads(cleaned)  # Lanza json.JSONDecodeError si el JSON está roto
    return EnrichmentResponse.model_validate(data)  # Lanza ValidationError si viola el esquema


def log_to_quarantine(title: str, raw_output: str, error_detail: str) -> None:
    """Guarda salidas inválidas en logs/quarantine.jsonl para auditoría."""
    QUARANTINE_FILE.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "title": title[:200],  # Trunca para evitar abuso de disco
        "error": error_detail[:500],
        "raw_output": raw_output[:2000],
    }
    with QUARANTINE_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


METRICS_FILE = BASE_DIR / "logs" / "llm_calls.jsonl"


def log_llm_metrics(
    status: str,
    model: str,
    latency_ms: float,
    prompt_tokens: int,
    completion_tokens: int,
    repaired: bool = False,
) -> None:
    """Registra latencia, tokens y estado de cada llamada en formato JSONL."""
    METRICS_FILE.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "model": model,
        "latency_ms": latency_ms,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "repaired": repaired,
    }
    with METRICS_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")