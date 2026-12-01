from __future__ import annotations

import json
from typing import Any

import httpx


TITLE_DESCRIPTION_SCHEMA = {
    "type": "object",
    "properties": {
        "video_id": {"type": "string"},
        "title_analysis": {
            "type": "object",
            "properties": {
                "main_topic": {"type": "string"},
                "approach": {"type": "string"},
                "target_audience": {"type": "string"},
                "emotional_appeal": {"type": "string"},
                "benefit_promise": {"type": "string"},
                "uses_urgency": {"type": "boolean"},
                "uses_numbers": {"type": "boolean"},
            },
            "required": [
                "main_topic", "approach", "target_audience", "emotional_appeal",
                "benefit_promise", "uses_urgency", "uses_numbers",
            ],
            "additionalProperties": False,
        },
        "description_analysis": {
            "type": "object",
            "properties": {
                "main_topics": {"type": "array", "items": {"type": "string"}},
                "calls_to_action": {"type": "array", "items": {"type": "string"}},
                "content_type": {"type": "string"},
            },
            "required": ["main_topics", "calls_to_action", "content_type"],
            "additionalProperties": False,
        },
    },
    "required": ["video_id", "title_analysis", "description_analysis"],
    "additionalProperties": False,
}

TRANSCRIPT_SCHEMA = {
    "type": "object",
    "properties": {
        "video_id": {"type": "string"},
        "transcript_analysis": {
            "type": "object",
            "properties": {
                "main_topics": {"type": "array", "items": {"type": "string"}},
                "approach": {"type": "string"},
                "target_audience": {"type": "string"},
                "emotional_appeal": {"type": "string"},
                "benefit_promise": {"type": "string"},
                "calls_to_action": {"type": "array", "items": {"type": "string"}},
                "content_type": {"type": "string"},
            },
            "required": [
                "main_topics", "approach", "target_audience", "emotional_appeal",
                "benefit_promise", "calls_to_action", "content_type",
            ],
            "additionalProperties": False,
        },
    },
    "required": ["video_id", "transcript_analysis"],
    "additionalProperties": False,
}

CHUNK_SCHEMA = {
    "type": "object",
    "properties": {
        "topics": {"type": "array", "items": {"type": "string"}},
        "approach": {"type": "string"},
        "target_audience_signals": {"type": "array", "items": {"type": "string"}},
        "emotional_appeals": {"type": "array", "items": {"type": "string"}},
        "benefit_promises": {"type": "array", "items": {"type": "string"}},
        "calls_to_action": {"type": "array", "items": {"type": "string"}},
        "content_type": {"type": "string"},
    },
    "required": [
        "topics", "approach", "target_audience_signals", "emotional_appeals",
        "benefit_promises", "calls_to_action", "content_type",
    ],
    "additionalProperties": False,
}

TEXT_SYSTEM_PROMPT = """Voce analisa titulo e descricao de videos do YouTube.
Responda somente com JSON valido no esquema solicitado. Escreva valores curtos e
consistentes em portugues, adequados para comparar videos. Nao invente dados."""

TRANSCRIPT_SYSTEM_PROMPT = """Voce analisa exclusivamente transcricoes de videos.
Identifique temas, abordagem, publico-alvo, apelo emocional, promessa de beneficio,
chamadas para acao e tipo de conteudo. Responda somente com JSON valido no esquema
solicitado, em portugues, sem inventar informacoes."""


class QwenTextAnalyzer:
    chunk_size = 28_000

    def __init__(self, base_url: str, model: str) -> None:
        self.base_url = base_url
        self.model = model

    async def _chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: dict[str, Any],
    ) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=httpx.Timeout(900.0, connect=15.0)) as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "stream": False,
                    "think": False,
                    "format": schema,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "options": {
                        "temperature": 0.1,
                        "seed": 42,
                        "num_ctx": 16_384,
                        "num_predict": 1_024,
                    },
                },
            )
            response.raise_for_status()
            content = response.json().get("message", {}).get("content", "")
        result = json.loads(content)
        if not isinstance(result, dict):
            raise ValueError("Qwen retornou uma resposta que nao e um objeto JSON.")
        return result

    async def analyze_title_description(self, video: dict[str, Any]) -> dict[str, Any]:
        video_id = str(video.get("videoId") or "")
        prompt = (
            f"video_id: {video_id}\n\nTITULO:\n{video.get('title') or '[vazio]'}"
            f"\n\nDESCRICAO:\n{video.get('description') or '[vazia]'}"
        )
        try:
            result = await self._chat_json(
                TEXT_SYSTEM_PROMPT, prompt, TITLE_DESCRIPTION_SCHEMA
            )
            result["video_id"] = video_id
            return result
        except (httpx.HTTPError, json.JSONDecodeError, ValueError) as exc:
            return {"video_id": video_id, "error": f"Analise textual indisponivel: {exc}"}

    @classmethod
    def _split_transcript(cls, text: str) -> list[str]:
        chunks: list[str] = []
        remaining = text.strip()
        while remaining:
            if len(remaining) <= cls.chunk_size:
                chunks.append(remaining)
                break
            cut = remaining.rfind(" ", 0, cls.chunk_size + 1)
            if cut < cls.chunk_size // 2:
                cut = cls.chunk_size
            chunks.append(remaining[:cut].strip())
            remaining = remaining[cut:].strip()
        return chunks

    async def analyze_transcript(self, video: dict[str, Any]) -> dict[str, Any]:
        video_id = str(video.get("videoId") or "")
        transcript = str(video.get("transcript") or "").strip()
        if not transcript:
            return {
                "video_id": video_id,
                "transcript_analysis": None,
                "status": video.get("transcriptStatus", "unavailable"),
            }

        try:
            chunks = self._split_transcript(transcript)
            if len(chunks) == 1:
                result = await self._chat_json(
                    TRANSCRIPT_SYSTEM_PROMPT,
                    f"video_id: {video_id}\n\nTRANSCRICAO COMPLETA:\n{chunks[0]}",
                    TRANSCRIPT_SCHEMA,
                )
            else:
                summaries = []
                for index, chunk in enumerate(chunks, start=1):
                    summaries.append(
                        await self._chat_json(
                            TRANSCRIPT_SYSTEM_PROMPT,
                            f"Analise o bloco {index} de {len(chunks)}. Extraia somente "
                            f"evidencias deste bloco.\n\nBLOCO:\n{chunk}",
                            CHUNK_SCHEMA,
                        )
                    )
                result = await self._chat_json(
                    TRANSCRIPT_SYSTEM_PROMPT,
                    f"video_id: {video_id}\n\nConsolide os resumos, remova repeticoes e "
                    f"priorize temas recorrentes:\n{json.dumps(summaries, ensure_ascii=False)}",
                    TRANSCRIPT_SCHEMA,
                )
            result["video_id"] = video_id
            return result
        except (httpx.HTTPError, json.JSONDecodeError, ValueError) as exc:
            return {"video_id": video_id, "error": f"Analise da transcricao indisponivel: {exc}"}
