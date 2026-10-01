from pydantic import BaseModel, Field, ConfigDict, model_validator, EmailStr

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


class UserSignUp(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')

    email: EmailStr
    password: str = Field(..., min_length=8, max_length=64)
    full_name: str | None = Field(default=None, max_length=100)

class UserLogIn(BaseModel): 
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid') 
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=64)