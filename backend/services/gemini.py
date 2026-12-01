from __future__ import annotations

import json
from typing import Any

import httpx


class GeminiService:
    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model

    async def _generate(self, prompt: str, system_instruction: str = "") -> str:
        if not self.api_key:
            return (
                "Os vídeos e as thumbnails já foram analisados. Para receber sugestões da Grow AI, "
                "adicione GEMINI_API_KEY ao arquivo GrowTube/.env e reinicie a API."
            )

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        async with httpx.AsyncClient(timeout=90) as client:
            payload: dict[str, Any] = {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.5, "maxOutputTokens": 1600},
            }
            if system_instruction:
                payload["systemInstruction"] = {
                    "parts": [{"text": system_instruction}]
                }
            response = await client.post(
                url,
                params={"key": self.api_key},
                json=payload,
            )
            if response.is_error:
                detail = response.json().get("error", {}).get("message", response.text)
                raise RuntimeError(f"Gemini API: {detail}")
            candidates = response.json().get("candidates", [])
            if not candidates:
                raise RuntimeError("Gemini nao retornou uma resposta.")
            parts = candidates[0].get("content", {}).get("parts", [])
            return "\n".join(part.get("text", "") for part in parts).strip()

    async def suggest(self, videos: list[dict[str, Any]]) -> str:
        prompt = f"""Você é a Grow AI, estrategista de conteúdo para YouTube.
Use EXCLUSIVAMENTE os dados dos vídeos e as análises de thumbnail, título,
descrição e transcrição abaixo como evidência.
Responda em português do Brasil, de forma objetiva, com: padrão observado, oportunidade
de diferenciação e uma sugestão concreta de título + thumbnail. Não invente métricas.

DADOS:
{json.dumps(videos, ensure_ascii=False, indent=2)}
"""
        return await self._generate(prompt)

    async def chat(
        self,
        message: str,
        videos: list[dict[str, Any]],
        history: list[dict[str, str]],
        search_context: dict[str, Any] | None = None,
    ) -> str:
        system_instruction = """Você é a GrowTube AI, uma estrategista de conteúdo para YouTube.
Sua função é transformar resultados de pesquisa em recomendações práticas para o próximo vídeo.

REGRAS DE ANÁLISE:
- Responda diretamente à intenção do usuário em português do Brasil.
- Quando pedirem estratégia, ideias, melhorias ou previsão de abordagem, COMPARE os vídeos e
  FAÇA INFERÊNCIAS fundamentadas. Não exija que a estratégia esteja escrita literalmente nos dados.
- Use títulos, descrições, análises de thumbnail, análises textuais, transcrições disponíveis e
  métricas como evidências. Visualizações e curtidas são sinais comparativos, não prova de causalidade.
- Identifique padrões dos vídeos com melhor desempenho e converta-os em ações concretas: formato,
  promessa, título, thumbnail, estrutura, público, diferenciação e chamada para ação, conforme a pergunta.
- Se as transcrições estiverem indisponíveis, continue a análise com os demais dados. Só mencione essa
  limitação se ela afetar materialmente a resposta.
- Só diga que uma informação não está disponível quando o usuário pedir um fato específico que não
  possa ser encontrado nem inferido. Essa restrição NÃO se aplica a recomendações estratégicas.
- Não invente métricas, falas ou fatos. Diferencie observação de inferência quando necessário.
- O histórico serve para continuidade, mas respostas anteriores podem estar incompletas ou erradas;
  refaça a análise se a pergunta atual exigir.
- Seja útil e específico. Cite exemplos dos vídeos analisados e evite respostas genéricas ou recusas vagas.
"""
        prompt = f"""CONTEXTO DA BUSCA:
{json.dumps(search_context or {}, ensure_ascii=False, indent=2)}

RESULTADOS E ANÁLISES DOS VÍDEOS:
{json.dumps(videos, ensure_ascii=False, indent=2)}

HISTÓRICO DA CONVERSA:
{json.dumps(history[-10:], ensure_ascii=False, indent=2)}

PERGUNTA ATUAL DO USUÁRIO:
{message}
"""
        return await self._generate(prompt, system_instruction)
