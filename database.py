from fastapi import Depends
from sqlmodel import SQLModel, Session, create_engine
from typing import Annotated
import os
from supabase import Client, create_client

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

engine = create_engine(DATABASE_URL)


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)