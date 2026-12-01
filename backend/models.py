from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class SearchRequest(BaseModel):
    keyword: str = Field(default="", max_length=160)
    channel: str = Field(default="", max_length=160)
    order: Literal["relevance", "viewCount"] = "relevance"

    @model_validator(mode="after")
    def require_filter(self) -> "SearchRequest":
        self.keyword = self.keyword.strip()
        self.channel = self.channel.strip()
        if not self.keyword and not self.channel:
            raise ValueError("Informe uma palavra-chave e/ou um canal.")
        return self


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    search_id: int = Field(alias="searchId", gt=0)
