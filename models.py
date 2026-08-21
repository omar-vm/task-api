from sqlalchemy import Text
from sqlmodel import Field, SQLModel


class Task(SQLModel, table=True):
    __tablename__ = "tasks"
    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(min_length=1, max_length=100, sa_type=Text)
    done: bool = Field(default=False)
