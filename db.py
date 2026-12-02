import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL") or "sqlite:///career_copilot.db"

connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
elif DATABASE_URL.startswith("mysql"):
    ssl_ca = os.getenv("DB_SSL_CA")
    connect_args = {"ssl": {"ca": ssl_ca}} if ssl_ca else {"ssl": {"ssl": True}}

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    connect_args=connect_args,
)

SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


def ensure_schema():
    """Ensure new columns exist on pre-existing tables."""
    inspector = inspect(engine)
    if "reports" in inspector.get_table_names():
        columns = {col["name"] for col in inspector.get_columns("reports")}
        if "jd_text" not in columns:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE reports ADD COLUMN jd_text TEXT"))
