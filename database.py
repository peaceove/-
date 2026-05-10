from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

SQLALCHEMY_DATABASE_URL = "sqlite:///./cognitive_health.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_startup_migrations():
    """SQLite 轻量迁移：为已有库追加 assessment_history.ai_analysis 列。"""
    with engine.begin() as conn:
        rows = conn.execute(text("PRAGMA table_info(assessment_history)")).fetchall()
        cols = {row[1] for row in rows}
        if cols and "ai_analysis" not in cols:
            conn.execute(text("ALTER TABLE assessment_history ADD COLUMN ai_analysis TEXT"))
