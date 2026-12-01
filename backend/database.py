from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import pymysql
from pymysql.cursors import DictCursor

from .config import settings


PASSWORD_ITERATIONS = 600_000


class DatabaseConnection:
    """Adaptador simples para consultas explícitas e transacionais."""

    def __init__(self) -> None:
        self._connection: pymysql.Connection | None = None

    def __enter__(self) -> "DatabaseConnection":
        self._connection = pymysql.connect(
            host=settings.db_host,
            port=settings.db_port,
            user=settings.db_user,
            password=settings.db_password,
            database=settings.db_name,
            charset="utf8mb4",
            cursorclass=DictCursor,
            autocommit=False,
            connect_timeout=5,
        )
        return self

    def execute(self, query: str, parameters: tuple[Any, ...] = ()) -> DictCursor:
        if self._connection is None:
            raise RuntimeError("Conexão com o banco não foi aberta.")
        cursor = self._connection.cursor()
        cursor.execute(query, parameters)
        return cursor

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        if self._connection is None:
            return
        try:
            if exc_type is None:
                self._connection.commit()
            else:
                self._connection.rollback()
        finally:
            self._connection.close()


def connect() -> DatabaseConnection:
    return DatabaseConnection()


def check_database() -> bool:
    try:
        with connect() as connection:
            row = connection.execute("SELECT 1 AS healthy").fetchone()
            return bool(row and row["healthy"] == 1)
    except pymysql.MySQLError:
        return False


def ensure_database_schema() -> None:
    """Aplica as adicoes do historico sem apagar bancos ja existentes."""
    with connect() as connection:
        column = connection.execute(
            """
            SELECT 1
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'buscador'
              AND COLUMN_NAME = 'resultados_json'
            """,
            (settings.db_name,),
        ).fetchone()
        if not column:
            connection.execute("ALTER TABLE buscador ADD COLUMN resultados_json JSON NULL")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS mensagem_chat (
                id_mensagem BIGINT NOT NULL AUTO_INCREMENT,
                id_buscador BIGINT NOT NULL,
                id_usuario INT NOT NULL,
                papel ENUM('user', 'assistant') NOT NULL,
                conteudo TEXT NOT NULL,
                criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (id_mensagem),
                KEY idx_mensagem_busca_criado (id_buscador, criado_em, id_mensagem),
                KEY idx_mensagem_usuario (id_usuario),
                CONSTRAINT fk_mensagem_buscador FOREIGN KEY (id_buscador)
                    REFERENCES buscador (id_buscador) ON DELETE CASCADE,
                CONSTRAINT fk_mensagem_usuario FOREIGN KEY (id_usuario)
                    REFERENCES usuario (id_usuario) ON DELETE CASCADE
            ) ENGINE=InnoDB
            """
        )


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    )
    return "pbkdf2_sha256${}${}${}".format(
        PASSWORD_ITERATIONS,
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations, salt_value, digest_value = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        salt = base64.b64decode(salt_value)
        expected = base64.b64decode(digest_value)
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, int(iterations)
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(connection: DatabaseConnection, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    expires_at = (datetime.now(timezone.utc) + timedelta(days=30)).replace(tzinfo=None)
    connection.execute(
        "INSERT INTO sessao (id_usuario, token_hash, expira_em) VALUES (%s, %s, %s)",
        (user_id, token_digest(token), expires_at),
    )
    return token


def get_user_by_token(token: str) -> dict[str, Any] | None:
    with connect() as connection:
        row = connection.execute(
            """
            SELECT u.id_usuario, u.nome_usuario, u.email_usuario
            FROM sessao s
            JOIN usuario u ON u.id_usuario = s.id_usuario
            WHERE s.token_hash = %s AND s.expira_em > UTC_TIMESTAMP()
            """,
            (token_digest(token),),
        ).fetchone()
    return dict(row) if row else None


def json_value(value: Any) -> str | None:
    if value is None:
        return None
    return json.dumps(value, ensure_ascii=False)


def parse_json(value: Any, fallback: Any) -> Any:
    if value is None:
        return fallback
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return fallback


def save_search(user_id: int, request: Any, videos: list[dict[str, Any]]) -> int:
    with connect() as connection:
        cursor = connection.execute(
            """
            INSERT INTO buscador (id_usuario, palavra_chave, canal, ordenacao, resultados_json)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (user_id, request.keyword, request.channel, request.order, json_value(videos)),
        )
        search_id = int(cursor.lastrowid)
        for position, video in enumerate(videos):
            youtube_id = video.get("videoId", "")
            connection.execute(
                """
                INSERT INTO video (
                    youtube_id, titulo_video, descricao_video, tags_video, transcricao,
                    canal, inscritos, likes, visualizacoes, thumb, atualizado_em
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, UTC_TIMESTAMP())
                ON DUPLICATE KEY UPDATE
                    titulo_video = VALUES(titulo_video),
                    descricao_video = VALUES(descricao_video),
                    tags_video = VALUES(tags_video),
                    transcricao = COALESCE(VALUES(transcricao), transcricao),
                    canal = VALUES(canal),
                    inscritos = VALUES(inscritos),
                    likes = VALUES(likes),
                    visualizacoes = VALUES(visualizacoes),
                    thumb = VALUES(thumb),
                    atualizado_em = UTC_TIMESTAMP()
                """,
                (
                    youtube_id,
                    video.get("title"),
                    video.get("description"),
                    json_value(video.get("tags")),
                    video.get("transcript"),
                    video.get("channelTitle"),
                    video.get("subscriberCount"),
                    video.get("likeCount"),
                    video.get("viewCount"),
                    (video.get("thumbnail") or {}).get("url"),
                ),
            )
            video_row = connection.execute(
                "SELECT id_video FROM video WHERE youtube_id = %s", (youtube_id,)
            ).fetchone()
            video_id = int(video_row["id_video"])
            connection.execute(
                "INSERT INTO buscador_video (id_buscador, id_video, posicao) VALUES (%s, %s, %s)",
                (search_id, video_id, position),
            )
            connection.execute(
                "INSERT INTO elemento_thumbnail (elementos, id_video, id_buscador) VALUES (%s, %s, %s)",
                (json_value(video.get("thumbnailAnalysis")), video_id, search_id),
            )
            connection.execute(
                "INSERT INTO analise_transcricao (transcricao, id_video, id_buscador) VALUES (%s, %s, %s)",
                (json_value(video.get("transcriptAnalysis")), video_id, search_id),
            )
            connection.execute(
                "INSERT INTO descricao_titulo (descricao_titulo, id_video, id_buscador) VALUES (%s, %s, %s)",
                (json_value(video.get("titleDescriptionAnalysis")), video_id, search_id),
            )
        return search_id


def save_chat_message(user_id: int, search_id: int, role: str, content: str) -> None:
    if role not in {"user", "assistant"}:
        raise ValueError("Papel de mensagem invalido.")
    with connect() as connection:
        owner = connection.execute(
            "SELECT 1 FROM buscador WHERE id_buscador = %s AND id_usuario = %s",
            (search_id, user_id),
        ).fetchone()
        if not owner:
            raise LookupError("Busca nao encontrada.")
        connection.execute(
            """
            INSERT INTO mensagem_chat (id_buscador, id_usuario, papel, conteudo)
            VALUES (%s, %s, %s, %s)
            """,
            (search_id, user_id, role, content),
        )


def load_search(user_id: int, search_id: int) -> dict[str, Any] | None:
    with connect() as connection:
        search = connection.execute(
            """
            SELECT id_buscador, palavra_chave, canal, ordenacao, criado_em, resultados_json
            FROM buscador
            WHERE id_buscador = %s AND id_usuario = %s
            """,
            (search_id, user_id),
        ).fetchone()
        if not search:
            return None

        videos = parse_json(search["resultados_json"], None)
        if videos is None:
            rows = connection.execute(
                """
                SELECT v.youtube_id, v.titulo_video, v.descricao_video, v.tags_video,
                       v.transcricao, v.canal, v.inscritos, v.likes, v.visualizacoes, v.thumb,
                       et.elementos, at.transcricao AS analise_transcricao,
                       dt.descricao_titulo
                FROM buscador_video bv
                JOIN video v ON v.id_video = bv.id_video
                LEFT JOIN elemento_thumbnail et
                  ON et.id_video = v.id_video AND et.id_buscador = bv.id_buscador
                LEFT JOIN analise_transcricao at
                  ON at.id_video = v.id_video AND at.id_buscador = bv.id_buscador
                LEFT JOIN descricao_titulo dt
                  ON dt.id_video = v.id_video AND dt.id_buscador = bv.id_buscador
                WHERE bv.id_buscador = %s
                ORDER BY bv.posicao
                """,
                (search_id,),
            ).fetchall()
            videos = [
                {
                    "videoId": row["youtube_id"],
                    "title": row["titulo_video"] or "",
                    "description": row["descricao_video"] or "",
                    "tags": parse_json(row["tags_video"], []),
                    "channelId": "",
                    "channelTitle": row["canal"] or "",
                    "publishedAt": "",
                    "duration": "",
                    "viewCount": int(row["visualizacoes"] or 0),
                    "likeCount": int(row["likes"] or 0),
                    "subscriberCount": int(row["inscritos"] or 0),
                    "thumbnail": {"url": row["thumb"] or ""},
                    "transcript": row["transcricao"],
                    "transcriptStatus": "available" if row["transcricao"] else "not_found",
                    "thumbnailAnalysis": parse_json(row["elementos"], {}),
                    "transcriptAnalysis": parse_json(row["analise_transcricao"], {}),
                    "titleDescriptionAnalysis": parse_json(row["descricao_titulo"], {}),
                }
                for row in rows
            ]

        messages = connection.execute(
            """
            SELECT papel, conteudo, criado_em
            FROM mensagem_chat
            WHERE id_buscador = %s AND id_usuario = %s
            ORDER BY id_mensagem
            """,
            (search_id, user_id),
        ).fetchall()
    return {
        "id": int(search["id_buscador"]),
        "keyword": search["palavra_chave"] or "",
        "channel": search["canal"] or "",
        "sort": "Visualizações" if search["ordenacao"] == "viewCount" else "Relevância",
        "date": search["criado_em"],
        "videos": videos,
        "messages": [
            {"role": row["papel"], "content": row["conteudo"], "date": row["criado_em"]}
            for row in messages
        ],
    }
