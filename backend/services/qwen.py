from __future__ import annotations

import base64
import json
from urllib.parse import urlparse
from typing import Any

import httpx


SYSTEM_PROMPT = """You are a visual analysis system specialized in YouTube thumbnails.
Analyze exactly one supplied thumbnail and return only valid JSON. Identify only directly
visible elements; do not infer marketing performance. Transcribe text literally and retain
its original language. Use unique strings in every array.

Required shape:
{
  "people": [],
  "objects": [],
  "graphic_elements": [],
  "texts": [],
  "main_colors": [],
  "composition": [],
  "visual_style": []
}
"""


class QwenThumbnailAnalyzer:
    def __init__(self, base_url: str, model: str) -> None:
        self.base_url = base_url
        self.model = model

    @staticmethod
    def _is_allowed_thumbnail_url(url: str, video_id: str) -> bool:
        parsed = urlparse(url)
        expected_path = f"/vi/{video_id}/maxresdefault.jpg"
        return (
            parsed.scheme == "https"
            and parsed.hostname in {"i.ytimg.com", "img.youtube.com"}
            and parsed.path == expected_path
            and not parsed.params
            and not parsed.query
            and not parsed.fragment
        )

    async def analyze(self, video: dict[str, Any]) -> dict[str, Any]:
        thumbnail_url = video.get("thumbnail", {}).get("url", "")
        if not thumbnail_url:
            return {"error": "Thumbnail indisponivel"}
        video_id = str(video.get("videoId") or "")
        if not self._is_allowed_thumbnail_url(thumbnail_url, video_id):
            return {
                "error": "Analise visual indisponivel: somente thumbnails maxresdefault.jpg sao aceitas"
            }

        timeout_seconds = 300.0
        timeout = httpx.Timeout(timeout_seconds, connect=15.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            try:
                image_response = await client.get(thumbnail_url)
                image_response.raise_for_status()
            except httpx.TimeoutException:
                return {
                    "error": (
                        "Analise visual indisponivel: timeout ao baixar a thumbnail"
                    )
                }
            except httpx.HTTPError as exc:
                detail = str(exc).strip() or type(exc).__name__
                return {
                    "error": f"Analise visual indisponivel: falha ao baixar a thumbnail: {detail}"
                }

            content_type = image_response.headers.get("content-type", "").lower()
            if not content_type.startswith("image/") or not image_response.content:
                return {
                    "error": (
                        "Analise visual indisponivel: a URL maxresdefault nao "
                        "retornou uma imagem valida"
                    )
                }
            image = base64.b64encode(image_response.content).decode("ascii")

            try:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "model": self.model,
                        "stream": False,
                        "format": "json",
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {
                                "role": "user",
                                "content": f"Analyze this thumbnail. Video ID: {video_id}",
                                "images": [image],
                            },
                        ],
                        "options": {"temperature": 0, "num_ctx": 16384},
                    },
                )
                response.raise_for_status()
            except httpx.TimeoutException:
                return {
                    "error": (
                        "Analise visual indisponivel: timeout de "
                        f"{int(timeout_seconds)} segundos aguardando o Ollama"
                    )
                }
            except httpx.HTTPError as exc:
                detail = str(exc).strip() or type(exc).__name__
                return {
                    "error": f"Analise visual indisponivel: falha ao acessar o Ollama: {detail}"
                }

            try:
                payload = response.json()
                content = payload.get("message", {}).get("content", "{}")
                analysis = json.loads(content)
            except (json.JSONDecodeError, AttributeError) as exc:
                detail = str(exc).strip() or type(exc).__name__
                return {
                    "error": f"Analise visual indisponivel: resposta invalida do Ollama: {detail}"
                }

            if not isinstance(analysis, dict):
                return {
                    "error": "Analise visual indisponivel: o Qwen retornou um valor que nao e um objeto JSON"
                }
            return analysis
