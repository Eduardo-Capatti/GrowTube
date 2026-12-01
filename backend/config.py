from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    db_host: str = os.getenv("DB_HOST", "127.0.0.1").strip()
    db_port: int = int(os.getenv("DB_PORT", "3307"))
    db_name: str = os.getenv("DB_NAME", "growtube").strip()
    db_user: str = os.getenv("DB_USER", "growtube").strip()
    db_password: str = os.getenv("DB_PASSWORD", "growtube_local_password")
    youtube_api_key: str = os.getenv("YOUTUBE_API_KEY", "").strip()
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    qwen_model: str = os.getenv("QWEN_MODEL", "qwen2.5vl:3b").strip()
    qwen_text_model: str = os.getenv("QWEN_TEXT_MODEL", "qwen3:4b").strip()
    transcript_languages: tuple[str, ...] = tuple(
        language.strip()
        for language in os.getenv("TRANSCRIPT_LANGUAGES", "pt,pt-BR,en").split(",")
        if language.strip()
    )
    transcript_interval_min: float = float(os.getenv("TRANSCRIPT_INTERVAL_MIN", "8"))
    transcript_interval_max: float = float(os.getenv("TRANSCRIPT_INTERVAL_MAX", "15"))
    transcript_proxy_url: str = os.getenv("YOUTUBE_TRANSCRIPT_PROXY", "").strip()
    transcript_ip_cooldown_seconds: int = int(
        os.getenv("TRANSCRIPT_IP_COOLDOWN_SECONDS", "21600")
    )
    output_file: Path = PROJECT_DIR / "elementos_thumbnails_qwen.json"
    title_description_output_file: Path = PROJECT_DIR / "analises_titulos_descricoes_qwen.json"
    transcript_analysis_output_file: Path = PROJECT_DIR / "analises_transcricoes_qwen.json"
    transcript_cache_file: Path = PROJECT_DIR / "transcricoes_cache.json"


settings = Settings()
