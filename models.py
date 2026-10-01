from sqlalchemy import Text
from sqlmodel import Field, SQLModel


class Task(SQLModel, table=True):
    __tablename__ = "tasks"
    
    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(min_length=1, max_length=100)
    done: bool = Field(default=False)


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: str | None = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    email: str = Field(unique=True, index=True)
    full_name: str | None = Field(default=None, max_length=100)
    disabled: bool | None = None