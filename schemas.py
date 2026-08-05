from pydantic import BaseModel, Field, ConfigDict, model_validator
from typing import Optional

class TaskCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    title: str = Field(..., min_length=1)

class TaskUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')

    title: Optional[str] = Field(None, min_length=1)
    done: Optional[bool] = None

    @model_validator(mode='after')
    def check_at_least_one_field(self) -> 'TaskUpdate':
        if self.title is None and self.done is None:
            raise ValueError("Body can't be empty.")
        
        return self