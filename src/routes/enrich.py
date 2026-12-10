import json
import os
from fastapi import APIRouter, HTTPException
from openai import APIConnectionError, APIError, APITimeoutError
from pydantic import ValidationError
from llm.schema import (
    EnrichmentRequest,
    EnrichmentResponse,
    CategoryEnum,
    QualityFlagEnum,
)
from llm.client import call_enrich_model, call_repair_model
from llm.parser import parse_and_validate, log_to_quarantine, log_llm_metrics

router = APIRouter()


@router.post("/enrich", response_model=EnrichmentResponse)
async def enrich_book(request: EnrichmentRequest):
    # 1. Kill-switch: apaga el endpoint sin detener la API
    if os.environ.get("LLM_ENABLED", "1") != "1":
        raise HTTPException(
            status_code=503,
            detail="AI enrichment service is currently disabled.",
        )

    # 2. Modo Stub
    if os.environ.get("LLM_STUB") == "1":
        return EnrichmentResponse(
            category=CategoryEnum.technical,
            summary="This is a hardcoded summary for stub mode.",
            quality_flags=[QualityFlagEnum.none],
            confidence=0.99,
        )

    model_name = os.environ.get("LLM_MODEL", "unknown")

    # 3. Llamada al LLM con manejo de timeouts y caídas de red
    try:
        res1 = call_enrich_model(request.title, request.description)
    except APITimeoutError:
        log_llm_metrics("timeout", model_name, 0, 0, 0)
        raise HTTPException(status_code=504, detail="LLM request timed out.")
    except (APIConnectionError, APIError):
        log_llm_metrics("upstream_error", model_name, 0, 0, 0)
        raise HTTPException(status_code=502, detail="LLM service is unavailable.")

    # 4. Validación y único intento de reparación
    try:
        validated = parse_and_validate(res1.content)
        log_llm_metrics("ok", model_name, res1.latency_ms, res1.prompt_tokens, res1.completion_tokens, repaired=False)
        return validated
    except (json.JSONDecodeError, ValidationError) as first_err:
        try:
            res2 = call_repair_model(res1.content, str(first_err))
        except APITimeoutError:
            log_llm_metrics("repair_timeout", model_name, res1.latency_ms, res1.prompt_tokens, res1.completion_tokens, repaired=True)
            raise HTTPException(status_code=504, detail="LLM repair request timed out.")
        except (APIConnectionError, APIError):
            log_llm_metrics("repair_upstream_error", model_name, res1.latency_ms, res1.prompt_tokens, res1.completion_tokens, repaired=True)
            raise HTTPException(status_code=502, detail="LLM service is unavailable.")

        total_latency = round(res1.latency_ms + res2.latency_ms, 2)
        total_prompt = res1.prompt_tokens + res2.prompt_tokens
        total_completion = res1.completion_tokens + res2.completion_tokens

        try:
            validated = parse_and_validate(res2.content)
            log_llm_metrics("repaired_ok", model_name, total_latency, total_prompt, total_completion, repaired=True)
            return validated
        except (json.JSONDecodeError, ValidationError) as second_err:
            log_llm_metrics("quarantined", model_name, total_latency, total_prompt, total_completion, repaired=True)
            log_to_quarantine(request.title, res2.content, str(second_err))
            raise HTTPException(
                status_code=422,
                detail="LLM output could not be validated after repair attempt.",
            )