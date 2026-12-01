from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pymysql
from fastapi import Depends, FastAPI, Header, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import (
    check_database,
    connect,
    create_session,
    ensure_database_schema,
    get_user_by_token,
    hash_password,
    load_search,
    save_chat_message,
    save_search,
    token_digest,
    verify_password,
)
from .models import ChatRequest, LoginRequest, RegisterRequest, SearchRequest
from .services.gemini import GeminiService
from .services.qwen import QwenThumbnailAnalyzer
from .services.qwen_text import QwenTextAnalyzer
from .services.transcripts import TranscriptService
from .services.youtube import YouTubeService


app = FastAPI(title="GrowTube API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.on_event("startup")
def migrate_database() -> None:
    try:
        ensure_database_schema()
    except pymysql.MySQLError as exc:
        # O healthcheck continuara sinalizando o banco indisponivel. Isso permite
        # que a API suba antes do container MySQL durante o desenvolvimento.
        print(f"Aviso: nao foi possivel atualizar o esquema do banco: {exc}")


def public_user(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": user["id_usuario"],
        "name": user["nome_usuario"],
        "email": user["email_usuario"],
    }


def bearer_token(authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Faça login para continuar.")
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status_code=401, detail="Sessão inválida.")
    return token


def current_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    user = get_user_by_token(bearer_token(authorization))
    if not user:
        raise HTTPException(status_code=401, detail="Sua sessão expirou. Entre novamente.")
    return user


def save_thumbnail_elements(path: Path, videos: list[dict[str, Any]]) -> None:
    payload = [
        {
            "thumbnail_id": video["videoId"],
            "thumbnail_url": video["thumbnail"]["url"],
            "elements": video.get("thumbnailAnalysis", {}),
        }
        for video in videos
    ]
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def save_json(path: Path, payload: Any) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def ready_message(keyword: str, channel: str) -> str:
    filters: list[str] = []
    if keyword:
        filters.append(f'pela palavra-chave "{keyword}"')
    if channel:
        filters.append(f'pelo canal "{channel}"')
    scope = " e ".join(filters)
    return f"Pronto! Finalizei a busca {scope}. O que você gostaria de saber?"


@app.get("/api/health")
async def health() -> dict[str, Any]:
    database_connected = check_database()
    return {
        "status": "ok" if database_connected else "degraded",
        "databaseConnected": database_connected,
        "youtubeConfigured": bool(settings.youtube_api_key),
        "geminiConfigured": bool(settings.gemini_api_key),
        "qwenThumbnailModel": settings.qwen_model,
        "qwenTextModel": settings.qwen_text_model,
    }


@app.post("/api/auth/register", status_code=201)
def register(request: RegisterRequest) -> dict[str, Any]:
    email = request.email.strip().lower()
    name = request.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Informe seu nome.")
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(status_code=422, detail="Informe um e-mail válido.")
    try:
        with connect() as connection:
            cursor = connection.execute(
                "INSERT INTO usuario (nome_usuario, email_usuario, senha_hash) VALUES (%s, %s, %s)",
                (name, email, hash_password(request.password)),
            )
            user_id = int(cursor.lastrowid)
            token = create_session(connection, user_id)
            user = {
                "id_usuario": user_id,
                "nome_usuario": name,
                "email_usuario": email,
            }
    except pymysql.err.IntegrityError as exc:
        raise HTTPException(status_code=409, detail="Este e-mail já está cadastrado.") from exc
    return {"token": token, "user": public_user(user)}


@app.post("/api/auth/login")
def login(request: LoginRequest) -> dict[str, Any]:
    with connect() as connection:
        row = connection.execute(
            "SELECT id_usuario, nome_usuario, email_usuario, senha_hash FROM usuario WHERE email_usuario = %s",
            (request.email.strip().lower(),),
        ).fetchone()
        if not row or not verify_password(request.password, row["senha_hash"]):
            raise HTTPException(status_code=401, detail="E-mail ou senha incorretos.")
        token = create_session(connection, int(row["id_usuario"]))
    return {"token": token, "user": public_user(dict(row))}


@app.get("/api/auth/me")
def me(user: dict[str, Any] = Depends(current_user)) -> dict[str, Any]:
    return {"user": public_user(user)}


@app.post("/api/auth/logout", status_code=204, response_class=Response)
def logout(authorization: str | None = Header(default=None)) -> Response:
    token = bearer_token(authorization)
    with connect() as connection:
        connection.execute("DELETE FROM sessao WHERE token_hash = %s", (token_digest(token),))
    return Response(status_code=204)


@app.get("/api/search/history")
def search_history(user: dict[str, Any] = Depends(current_user)) -> dict[str, Any]:
    with connect() as connection:
        rows = connection.execute(
            """
            SELECT id_buscador, palavra_chave, canal, ordenacao, criado_em
            FROM buscador
            WHERE id_usuario = %s
            ORDER BY id_buscador DESC
            LIMIT 10
            """,
            (user["id_usuario"],),
        ).fetchall()
    return {
        "history": [
            {
                "id": row["id_buscador"],
                "keyword": row["palavra_chave"] or "Todos os temas",
                "channel": row["canal"] or "Todos os canais",
                "sort": "Visualizações" if row["ordenacao"] == "viewCount" else "Relevância",
                "date": row["criado_em"],
            }
            for row in rows
        ]
    }


@app.get("/api/search/{search_id}")
def search_detail(
    search_id: int, user: dict[str, Any] = Depends(current_user)
) -> dict[str, Any]:
    result = load_search(int(user["id_usuario"]), search_id)
    if not result:
        raise HTTPException(status_code=404, detail="Busca não encontrada.")
    return result


@app.post("/api/search")
async def search(
    request: SearchRequest, user: dict[str, Any] = Depends(current_user)
) -> dict[str, Any]:
    try:
        youtube = YouTubeService(settings.youtube_api_key)
        videos = await youtube.search(request.keyword, request.channel, request.order)
        if not videos:
            search_id = save_search(int(user["id_usuario"]), request, [])
            message = "Nenhum vídeo foi encontrado com esses filtros."
            save_chat_message(int(user["id_usuario"]), search_id, "assistant", message)
            return {"videos": [], "suggestion": message, "searchId": search_id}

        # Transcreve logo apos a busca. Cache, espera aleatoria e circuit breaker
        # evitam requisicoes repetidas e interrompem novas tentativas se o IP for limitado.
        transcripts = TranscriptService(
            settings.transcript_cache_file,
            settings.transcript_languages,
            settings.transcript_interval_min,
            settings.transcript_interval_max,
            settings.transcript_proxy_url,
            settings.transcript_ip_cooldown_seconds,
        )
        await transcripts.enrich(videos)

        qwen = QwenThumbnailAnalyzer(settings.ollama_base_url, settings.qwen_model)
        # O Ollama local processa o modelo visual com recursos compartilhados. Enviar
        # todas as thumbnails ao mesmo tempo deixa as requisicoes em fila ate o timeout.
        # O processamento sequencial permite que cada imagem conclua antes da proxima.
        for video in videos:
            video["thumbnailAnalysis"] = await qwen.analyze(video)

        save_thumbnail_elements(settings.output_file, videos)

        text_analyzer = QwenTextAnalyzer(
            settings.ollama_base_url, settings.qwen_text_model
        )
        title_description_analyses = []
        for video in videos:
            analysis = await text_analyzer.analyze_title_description(video)
            title_description_analyses.append(analysis)
            video["titleDescriptionAnalysis"] = analysis
        save_json(settings.title_description_output_file, title_description_analyses)

        transcript_analyses = []
        for video in videos:
            analysis = await text_analyzer.analyze_transcript(video)
            transcript_analyses.append(analysis)
            video["transcriptAnalysis"] = analysis
        save_json(settings.transcript_analysis_output_file, transcript_analyses)

        search_id = save_search(int(user["id_usuario"]), request, videos)
        message = ready_message(request.keyword, request.channel)
        save_chat_message(int(user["id_usuario"]), search_id, "assistant", message)
        # A mensagem inicial nao usa creditos. Os dados completos ficam salvos e
        # so sao enviados ao Gemini quando o usuario fizer uma pergunta.
        return {"videos": videos, "suggestion": message, "searchId": search_id}
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/chat")
async def chat(
    request: ChatRequest, user: dict[str, Any] = Depends(current_user)
) -> dict[str, str]:
    user_id = int(user["id_usuario"])
    search_result = load_search(user_id, request.search_id)
    if not search_result:
        raise HTTPException(status_code=404, detail="Busca não encontrada.")
    try:
        save_chat_message(user_id, request.search_id, "user", request.message)
        answer = await GeminiService(settings.gemini_api_key, settings.gemini_model).chat(
            request.message,
            search_result["videos"],
            [
                {"role": message["role"], "content": message["content"]}
                for message in search_result["messages"]
            ],
            {
                "keyword": search_result["keyword"],
                "channel": search_result["channel"],
                "sort": search_result["sort"],
            },
        )
        save_chat_message(user_id, request.search_id, "assistant", answer)
        return {"answer": answer}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
