import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _env(name: str, default: str) -> str:
    return os.getenv(name) or default


@dataclass
class Settings:
    generator_model: str = field(default_factory=lambda: _env("GENERATOR_MODEL", "claude-opus-5-6"))
    evaluator_model: str = field(default_factory=lambda: _env("EVALUATOR_MODEL", "claude-opus-5-6"))
    embedding_model: str = "BAAI/bge-m3"  # runs locally; Anthropic has no embeddings API
    # cosine similarity; measure with scripts/check_threshold.py
    score_threshold: float = field(default_factory=lambda: float(_env("SCORE_THRESHOLD", "0.52")))
    top_k: int = 8
    chroma_dir: str = str(ROOT / "data" / "chroma")


def missing_keys() -> list[str]:
    return [n for n in ("ANTHROPIC_API_KEY",) if not os.getenv(n)]
