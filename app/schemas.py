from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator


class ResearchRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    query: str = Field(min_length=3, max_length=600)
    max_results: int = Field(default=5, ge=1, le=10)
    source: Literal["web", "sample", "url"] = "web"
    mode: Literal["qwen", "extractive"] | None = None
    url: HttpUrl | None = None

    @model_validator(mode="after")
    def validate_source(self):
        if (self.source == "url") != (self.url is not None):
            raise ValueError("Supply a URL only for the public URL source.")
        return self


class SourceRequest(BaseModel):
    url: HttpUrl


class SourceOut(BaseModel):
    id: int
    title: str
    url: str
    excerpt: str
    kind: str
    score: float | None


class ResearchResponse(BaseModel):
    session_id: int
    query: str
    created_at: str
    answer: str
    mode: str
    source: str
    input_url: str | None = None
    warning: str | None
    sources: list[SourceOut]
    stats: dict[str, int]
