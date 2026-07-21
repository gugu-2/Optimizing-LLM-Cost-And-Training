import os
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # ── Gateway ────────────────────────────────────────────────────
    APP_NAME: str = "Project Cerberus"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    # ── Cache backends ─────────────────────────────────────────────
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    # Vector cache: now embedded via TurboVecStore (no host/port needed)
    # QDRANT config removed — Qdrant replaced by local turbovec SIMD index

    # Use mock in-memory backends when real services aren't available
    REDIS_DB: int = 0
    REDIS_PASSWORD: str = ""
    USE_MOCK_CACHE: bool = os.getenv("USE_MOCK_CACHE", "false").lower() == "true"
    USE_MOCK_LLM: bool = os.getenv("USE_MOCK_LLM", "false").lower() == "true"
    
    # Cache Thresholds ───────────────────────────────────────────
    EXACT_CACHE_TTL: int = int(os.getenv("EXACT_CACHE_TTL", "3600"))          # 1 hour
    SEMANTIC_CACHE_TTL: int = int(os.getenv("SEMANTIC_CACHE_TTL", "86400"))    # 24 hours
    DEFAULT_SIMILARITY_THRESHOLD: float = float(os.getenv("SIMILARITY_THRESHOLD", "0.90"))
    TWEAK_THRESHOLD_LOW: float = float(os.getenv("TWEAK_THRESHOLD_LOW", "0.75"))  # tweak zone lower bound

    # ── LLM providers ──────────────────────────────────────────────
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")

    # Default model routing
    DEFAULT_MODEL: str = os.getenv("DEFAULT_MODEL", "gemini/gemini-1.5-flash")
    TWEAK_MODEL: str = os.getenv("TWEAK_MODEL", "gemini/gemini-2.5-flash")   # cheap model for Tweak Engine
    JUDGE_MODEL: str = os.getenv("JUDGE_MODEL", "gemini/gemini-2.5-flash")   # cheap model for scoring

    # ── Database ───────────────────────────────────────────────────
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        # Bug fix: asyncpg uses postgresql://, NOT postgresql+asyncpg:// (that's SQLAlchemy format)
        "postgresql://cerberus:cerberus_password@localhost:5432/cerberus_db"
    )

    # ── Embedding model ────────────────────────────────────────────
    # Note: EmbeddingService hardcodes 'text-embedding-004' (Google Gemini API) regardless
    # of this value due to Windows Python 3.13 binary dependency issues with sentence-transformers.
    # This config key is preserved for future cross-platform support.
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-004")
    EMBEDDING_DIM: int = int(os.getenv("EMBEDDING_DIM", "768"))

    # ── Rate limiting (default per tenant) ────────────────────────
    DEFAULT_RATE_LIMIT_RPM: int = int(os.getenv("DEFAULT_RATE_LIMIT_RPM", "60"))

settings = Settings()
