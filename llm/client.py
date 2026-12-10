import json
import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

# Resuelve la ruta absoluta hacia prompts/enrich-v1.md desde la raíz del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent
PROMPT_PATH = BASE_DIR / "prompts" / "enrich-v1.md"


def load_system_prompt() -> str:
    """Carga el prompt versionado desde disco."""
    if not PROMPT_PATH.is_file():
        raise FileNotFoundError(f"Prompt file not found: {PROMPT_PATH}")
    return PROMPT_PATH.read_text(encoding="utf-8")


def get_llm_client() -> OpenAI:
    """Instancia el cliente OpenAI apuntando a Ollama mediante variables de entorno."""
    return OpenAI(
        base_url=os.environ["LLM_BASE_URL"],
        api_key=os.environ["LLM_API_KEY"],
    )


def call_enrich_model(title: str, description: str) -> str:
    """Envía los datos del libro a Ollama y retorna la respuesta cruda."""
    client = get_llm_client()
    system_prompt = load_system_prompt()

    # Serializar como JSON evita que el texto del usuario rompa la estructura del mensaje
    user_payload = json.dumps(
        {"title": title, "description": description},
        ensure_ascii=False,
    )

    response = client.chat.completions.create(
        model=os.environ["LLM_MODEL"],
        temperature=0.1,  # Baja temperatura para salidas deterministas
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_payload},
        ],
    )

    return response.choices[0].message.content or ""

def call_repair_model(raw_output: str, error_message: str) -> str:
    """Pide al modelo corregir una salida inválida enviando el error exacto."""
    client = get_llm_client()
    system_prompt = load_system_prompt()

    repair_payload = (
        f"Your previous output failed validation.\n"
        f"Error: {error_message}\n"
        f"Previous output: {raw_output}\n"
        f"Return ONLY a valid JSON object matching the required schema."
    )

    response = client.chat.completions.create(
        model=os.environ["LLM_MODEL"],
        temperature=0.0,  # Temperatura 0 para máxima adherencia al corregir
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": repair_payload},
        ],
    )

    return response.choices[0].message.content or ""