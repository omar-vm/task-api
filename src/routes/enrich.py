import os
from fastapi import APIRouter, HTTPException
from src.llm.schema import EnrichmentRequest, EnrichmentResponse, CategoryEnum, QualityFlagEnum

router = APIRouter() 

@router.post("/enrich", response_model=EnrichmentResponse)
async def enrich_book(request: EnrichmentRequest):
    """
    Recibe datos sucios de un libro y devuelve información clasificada y resumida.
    """
    
    # MODO STUB: Si la variable está en 1, evitamos llamar a la IA
    if os.environ.get("LLM_STUB") == "1":
        return EnrichmentResponse(
            category=CategoryEnum.technical,
            summary="This is a hardcoded summary for stub mode.",
            quality_flags=[QualityFlagEnum.none],
            confidence=0.99
        )
    
    # En la Etapa 2 reemplazaremos este error con la llamada real a Ollama
    raise HTTPException(status_code=501, detail="Model call not implemented yet. Use LLM_STUB=1")