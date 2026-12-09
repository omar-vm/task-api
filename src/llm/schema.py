from pydantic import BaseModel, Field
from enum import Enum
from typing import List


# ==========================================
# Listas cerradas (Enums)
# ==========================================
class CategoryEnum(str, Enum):
    fiction = "fiction"
    non_fiction = "non_fiction"
    children = "children"
    technical = "technical"
    other = "other"

class QualityFlagEnum(str, Enum):
    missing_info = "missing_info"
    promotional_spam = "promotional_spam"
    messy_formatting = "messy_formatting"
    none = "none"


# ==========================================
# Esquemas de Validación (Input / Output)
# ==========================================
class EnrichmentRequest(BaseModel):
    title: str = Field(..., max_length=200, description="Título del libro")
    description: str = Field(..., max_length=5000, description="Descripción cruda del scraper")

class EnrichmentResponse(BaseModel):
    category: CategoryEnum
    summary: str
    quality_flags: List[QualityFlagEnum]
    confidence: float = Field(..., ge=0.0, le=1.0, description="Nivel de certeza de 0.0 a 1.0")