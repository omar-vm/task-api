import json
import os
from fastapi import APIRouter, HTTPException
from pydantic import ValidationError
from llm.schema import (
    EnrichmentRequest,
    EnrichmentResponse,
    CategoryEnum,
    QualityFlagEnum,
)
from llm.client import call_enrich_model, call_repair_model
from llm.parser import parse_and_validate, log_to_quarantine

router = APIRouter()


@router.post("/enrich", response_model=EnrichmentResponse)
async def enrich_book(request: EnrichmentRequest):
    if os.environ.get("LLM_STUB") == "1":
        return EnrichmentResponse(
            category=CategoryEnum.technical,
            summary="This is a hardcoded summary for stub mode.",
            quality_flags=[QualityFlagEnum.none],
            confidence=0.99,
        )

    # Intento 1: llamada normal + limpieza y validación
    raw_output = call_enrich_model(request.title, request.description)
    try:
        return parse_and_validate(raw_output)
    except (json.JSONDecodeError, ValidationError) as first_err:
        # Intento 2: único reintento de reparación
        repaired_output = call_repair_model(raw_output, str(first_err))
        try:
            return parse_and_validate(repaired_output)
        except (json.JSONDecodeError, ValidationError) as second_err:
            # Guarda en cuarentena y devuelve 422 sin exponer texto crudo al cliente
            log_to_quarantine(request.title, repaired_output, str(second_err))
            raise HTTPException(
                status_code=422,
                detail="LLM output could not be validated after repair attempt.",
            )