from sqlmodel import create_engine, SQLModel, Session
from app import config

# connect_args={"check_same_thread": False} is required only for SQLite.
# It allows multiple threads to access the database for async requests.
engine = create_engine(
    config.DATABASE_URL, 
    connect_args={"check_same_thread": False} if config.DATABASE_URL.startswith("sqlite") else {}
)

def init_db():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session
