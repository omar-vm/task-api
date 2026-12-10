import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
#PROMPT_PATH = BASE_DIR / "prompts" / "enrich-v1.md"
PROMPT_PATH = BASE_DIR / "prompts" / "enrich-v2.md"



@dataclass
class LLMCallResult:
    content: str
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


def load_system_prompt() -> str:
    if not PROMPT_PATH.is_file():
        raise FileNotFoundError(f"Prompt file not found: {PROMPT_PATH}")
    return PROMPT_PATH.read_text(encoding="utf-8")


def get_llm_client() -> OpenAI:
    """Instancia el cliente con timeout real y reintentos ante fallos de red."""
    try:
        timeout = float(os.environ.get("LLM_TIMEOUT", "30"))
    except ValueError:
        timeout = 30.0

    return OpenAI(
        base_url=os.environ["LLM_BASE_URL"],
        api_key=os.environ["LLM_API_KEY"],
        timeout=timeout,
        max_retries=2,  # Reintentos automáticos con backoff para errores transitorios de red
    )


def _execute_chat_call(messages: list[dict[str, str]], temperature: float) -> LLMCallResult:
    """Ejecuta la llamada al LLM midiendo latencia y consumo de tokens."""
    client = get_llm_client()
    start = time.perf_counter()

    response = client.chat.completions.create(
        model=os.environ["LLM_MODEL"],
        temperature=temperature,
        messages=messages,
    )

    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    usage = response.usage

    return LLMCallResult(
        content=response.choices[0].message.content or "",
        latency_ms=latency_ms,
        prompt_tokens=usage.prompt_tokens if usage else 0,
        completion_tokens=usage.completion_tokens if usage else 0,
        total_tokens=usage.total_tokens if usage else 0,
    )


def call_enrich_model(title: str, description: str) -> LLMCallResult:
    system_prompt = load_system_prompt()
    user_payload = json.dumps({"title": title, "description": description}, ensure_ascii=False)

    return _execute_chat_call(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_payload},
        ],
        temperature=0.1,
    )


def call_repair_model(raw_output: str, error_message: str) -> LLMCallResult:
    system_prompt = load_system_prompt()
    repair_payload = (
        f"Your previous output failed validation.\n"
        f"Error: {error_message}\n"
        f"Previous output: {raw_output}\n"
        f"Return ONLY a valid JSON object matching the required schema."
    )

    return _execute_chat_call(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": repair_payload},
        ],
        temperature=0.0,
    )