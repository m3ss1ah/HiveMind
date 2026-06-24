import os
from datetime import datetime, timezone

from loguru import logger
from sqlalchemy import (
    create_engine,
    text,
    Column,
    Integer,
    String,
    Float,
    DateTime,
    JSON,
    Boolean,
    Text,
)
from sqlalchemy.orm import declarative_base, sessionmaker

from backend.config import settings

Base = declarative_base()


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class Ticker(Base):
    """A stock ticker actively tracked by the Market Monitor agent."""

    __tablename__ = "tickers"

    ticker = Column(String(10), primary_key=True, index=True)
    name = Column(String(120), nullable=True)
    sector = Column(String(60), nullable=True)
    is_active = Column(Boolean, default=True)
    added_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Alert(Base):
    """An anomaly event detected by the pipeline, enriched by agents."""

    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    ticker = Column(String(10), index=True, nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    trigger_type = Column(String(50), nullable=False)
    magnitude = Column(String(20), nullable=True)
    z_score = Column(Float, nullable=True)
    priority = Column(String(20), nullable=True)  # Low / High / Very High
    primary_driver = Column(Text, nullable=True)

    # Agent outputs (stored as JSON blobs matching the explainability schema)
    news_summary = Column(JSON, nullable=True)
    bull_thesis = Column(JSON, nullable=True)
    bear_thesis = Column(JSON, nullable=True)
    verdict = Column(JSON, nullable=True)
    risk_flags = Column(JSON, nullable=True)
    sources = Column(JSON, nullable=True)


class SentimentRecord(Base):
    """Rolling sentiment snapshots for a ticker (used for velocity calc)."""

    __tablename__ = "sentiment_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(10), index=True, nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    score = Column(Float, nullable=False)
    velocity = Column(Float, nullable=True)
    social_volume = Column(Integer, nullable=True)


# ---------------------------------------------------------------------------
# Connection Manager
# ---------------------------------------------------------------------------
class DatabaseManager:
    """
    Connects to PostgreSQL.  Falls back to a local SQLite file automatically
    so the app can always start, even without Docker containers running.
    """

    def __init__(self):
        self.is_sqlite = False
        db_url = settings.DATABASE_URL

        try:
            logger.info("Connecting to PostgreSQL …")
            self.engine = create_engine(db_url, pool_pre_ping=True, pool_size=5)
            # Execute a real connectivity test
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("✓  Connected to PostgreSQL.")
        except Exception as e:
            logger.warning(f"PostgreSQL unavailable ({type(e).__name__}). Falling back to SQLite.")
            self.is_sqlite = True
            db_dir = os.path.dirname(os.path.abspath(__file__))
            sqlite_path = os.path.join(db_dir, "hivemind_local.db")
            db_url = f"sqlite:///{sqlite_path}"
            self.engine = create_engine(db_url, connect_args={"check_same_thread": False})
            logger.info(f"   SQLite path: {sqlite_path}")

        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        # Create / verify tables
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("✓  Database tables verified / created.")
        except Exception as err:
            logger.critical(f"Schema creation failed: {err}")

    def get_session(self):
        """Return a new session (use in `with` blocks or as a FastAPI Depends)."""
        db = self.SessionLocal()
        try:
            yield db
        finally:
            db.close()


db_manager = DatabaseManager()
