from pydantic import BaseModel, Field, ConfigDict, model_validator

class Task(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., gt=0)
    title: str
    done: bool

class TaskCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    title: str = Field(..., min_length=1, max_length=100)

class TaskUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')

    title: str | None = Field(None, min_length=1, max_length=100)
    done: bool | None = None

    @model_validator(mode='after')
    def check_at_least_one_field(self) -> 'TaskUpdate':
        if self.title is None and self.done is None:
            raise ValueError("Body can't be empty.")

        return self
