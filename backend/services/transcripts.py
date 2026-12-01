from __future__ import annotations

import asyncio
import json
import random
import time
from pathlib import Path
from typing import Any

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    IpBlocked,
    NoTranscriptFound,
    RequestBlocked,
    TranscriptsDisabled,
    VideoUnavailable,
)
from youtube_transcript_api.proxies import GenericProxyConfig


class TranscriptService:
    """Busca legendas sequencialmente, com cache e protecao contra bloqueio."""

    def __init__(
        self,
        cache_file: Path,
        languages: tuple[str, ...],
        interval_min: float,
        interval_max: float,
        proxy_url: str = "",
        ip_cooldown_seconds: int = 21_600,
    ) -> None:
        self.cache_file = cache_file
        self.languages = list(languages) or ["pt", "pt-BR", "en"]
        self.interval_min = max(0.0, interval_min)
        self.interval_max = max(self.interval_min, interval_max)
        self.ip_cooldown_seconds = max(0, ip_cooldown_seconds)
        self.api = self._create_api(proxy_url)

    @staticmethod
    def _create_api(proxy_url: str) -> YouTubeTranscriptApi:
        if not proxy_url:
            return YouTubeTranscriptApi()
        proxy = GenericProxyConfig(http_url=proxy_url, https_url=proxy_url)
        return YouTubeTranscriptApi(proxy_config=proxy)

    def _load_cache(self) -> dict[str, Any]:
        if not self.cache_file.is_file():
            return {"blockedUntil": 0, "videos": {}}
        try:
            data = json.loads(self.cache_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {"blockedUntil": 0, "videos": {}}
        if not isinstance(data, dict) or not isinstance(data.get("videos"), dict):
            return {"blockedUntil": 0, "videos": {}}
        return data

    def _save_cache(self, cache: dict[str, Any]) -> None:
        temporary = self.cache_file.with_suffix(self.cache_file.suffix + ".tmp")
        temporary.write_text(
            json.dumps(cache, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        try:
            temporary.replace(self.cache_file)
        except PermissionError:
            self.cache_file.write_text(
                json.dumps(cache, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            temporary.unlink(missing_ok=True)

    def _safe_save_cache(self, cache: dict[str, Any]) -> None:
        try:
            self._save_cache(cache)
        except OSError as exc:
            print(f"Aviso: nao foi possivel salvar o cache de transcricoes: {exc}")

    def _fetch_sync(self, video_id: str) -> str:
        transcript = self.api.fetch(video_id, languages=self.languages)
        return " ".join(item.text for item in transcript).strip()

    async def enrich(self, videos: list[dict[str, Any]]) -> None:
        cache = self._load_cache()
        cached_videos: dict[str, Any] = cache["videos"]
        blocked_until = float(cache.get("blockedUntil") or 0)
        network_requests = 0
        ip_limited = blocked_until > time.time()

        for video in videos:
            video_id = str(video.get("videoId") or "")
            cached = cached_videos.get(video_id)
            if isinstance(cached, dict):
                video["transcript"] = cached.get("transcript")
                video["transcriptStatus"] = cached.get("status", "unavailable")
                continue

            if ip_limited:
                video["transcript"] = None
                video["transcriptStatus"] = "skipped_ip_limit"
                continue

            if network_requests and self.interval_max > 0:
                await asyncio.sleep(
                    random.uniform(self.interval_min, self.interval_max)
                )
            network_requests += 1

            try:
                text = await asyncio.to_thread(self._fetch_sync, video_id)
                status = "available" if text else "not_found"
                record = {"status": status, "transcript": text or None}
                cached_videos[video_id] = record
                video["transcript"] = record["transcript"]
                video["transcriptStatus"] = status
                self._safe_save_cache(cache)
            except (RequestBlocked, IpBlocked) as exc:
                ip_limited = True
                cache["blockedUntil"] = time.time() + self.ip_cooldown_seconds
                video["transcript"] = None
                video["transcriptStatus"] = "blocked_ip"
                video["transcriptError"] = type(exc).__name__
                self._safe_save_cache(cache)
            except TranscriptsDisabled:
                self._store_unavailable(cache, video, "disabled")
            except NoTranscriptFound:
                self._store_unavailable(cache, video, "not_found")
            except VideoUnavailable:
                self._store_unavailable(cache, video, "video_unavailable")
            except Exception as exc:
                # Falhas temporarias nao entram no cache, permitindo nova tentativa.
                video["transcript"] = None
                video["transcriptStatus"] = "error"
                video["transcriptError"] = f"{type(exc).__name__}: {exc}"

    def _store_unavailable(
        self,
        cache: dict[str, Any],
        video: dict[str, Any],
        status: str,
    ) -> None:
        video_id = str(video.get("videoId") or "")
        record = {"status": status, "transcript": None}
        cache["videos"][video_id] = record
        video["transcript"] = None
        video["transcriptStatus"] = status
        self._safe_save_cache(cache)
