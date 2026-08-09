from fastapi import Depends
from sqlmodel import SQLModel, Session, create_engine
from typing import Annotated


engine = create_engine("sqlite:///tasks.db")


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]