from __future__ import annotations

from typing import Any

import httpx


class YouTubeService:
    base_url = "https://www.googleapis.com/youtube/v3"
    thumbnail_base_url = "https://i.ytimg.com/vi"

    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise ValueError("YOUTUBE_API_KEY nao foi configurada no arquivo GrowTube/.env.")
        self.api_key = api_key

    async def _get(self, resource: str, params: dict[str, Any]) -> dict[str, Any]:
        params["key"] = self.api_key
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(f"{self.base_url}/{resource}", params=params)
            if response.is_error:
                detail = response.json().get("error", {}).get("message", response.text)
                raise RuntimeError(f"YouTube API: {detail}")
            return response.json()

    async def resolve_channel_id(self, channel: str) -> str:
        if channel.startswith("UC") and len(channel) >= 20:
            return channel

        data = await self._get(
            "search",
            {"part": "snippet", "type": "channel", "q": channel, "maxResults": 1},
        )
        items = data.get("items", [])
        if not items:
            raise ValueError(f"Canal nao encontrado: {channel}")
        return str(items[0]["id"]["channelId"])

    async def search(self, keyword: str, channel: str, order: str) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "part": "snippet",
            "type": "video",
            "maxResults": 10,
            "order": order,
            "regionCode": "BR",
            "relevanceLanguage": "pt",
            "safeSearch": "moderate",
        }
        if keyword:
            params["q"] = keyword
        if channel:
            params["channelId"] = await self.resolve_channel_id(channel)

        search_data = await self._get("search", params)
        video_ids = [
            item.get("id", {}).get("videoId")
            for item in search_data.get("items", [])
            if item.get("id", {}).get("videoId")
        ][:10]
        if not video_ids:
            return []

        detail_data = await self._get(
            "videos",
            {"part": "snippet,statistics,contentDetails", "id": ",".join(video_ids)},
        )
        by_id = {item["id"]: item for item in detail_data.get("items", [])}
        videos = [self._normalize(by_id[video_id]) for video_id in video_ids if video_id in by_id]

        channel_ids = sorted({video["channelId"] for video in videos if video["channelId"]})
        if channel_ids:
            channel_data = await self._get(
                "channels",
                {"part": "statistics", "id": ",".join(channel_ids)},
            )
            subscribers = {
                item["id"]: int(item.get("statistics", {}).get("subscriberCount", 0))
                for item in channel_data.get("items", [])
            }
            for video in videos:
                video["subscriberCount"] = subscribers.get(video["channelId"], 0)

        return videos

    @staticmethod
    def _normalize(item: dict[str, Any]) -> dict[str, Any]:
        snippet = item.get("snippet", {})
        statistics = item.get("statistics", {})
        content = item.get("contentDetails", {})
        video_id = str(item["id"])
        # A API pode anunciar variantes como fhddefault/uhddefault com dimensoes
        # maiores, embora essas URLs retornem 404. A maxresdefault e a unica
        # variante aceita pelo pipeline visual e pode ser derivada do ID.
        thumbnail_url = (
            f"{YouTubeService.thumbnail_base_url}/{video_id}/maxresdefault.jpg"
        )
        return {
            "videoId": video_id,
            "title": snippet.get("title", ""),
            "description": snippet.get("description", ""),
            "channelId": snippet.get("channelId", ""),
            "channelTitle": snippet.get("channelTitle", ""),
            "publishedAt": snippet.get("publishedAt", ""),
            "categoryId": snippet.get("categoryId", ""),
            "tags": snippet.get("tags", []),
            "duration": content.get("duration", ""),
            "viewCount": int(statistics.get("viewCount", 0)),
            "likeCount": int(statistics.get("likeCount", 0)),
            "commentCount": int(statistics.get("commentCount", 0)),
            "subscriberCount": 0,
            "thumbnail": {
                "url": thumbnail_url,
                "width": 1280,
                "height": 720,
            },
        }
