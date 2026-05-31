"""RAG microservice: embed biodata chunks into Chroma and retrieve similar profiles."""
from __future__ import annotations

import re
import uuid
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings

app = FastAPI(title="Matrimonial RAG Service", version="0.1.0")


class AppSettings(BaseSettings):
    chroma_host: str = "chroma"
    chroma_port: int = 8000
    collection_name: str = "matrimonial_bios"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = AppSettings()
_client: chromadb.HttpClient | None = None
_collection = None


def get_collection():
    global _client, _collection
    if _collection is None:
        _client = chromadb.HttpClient(
            host=settings.chroma_host,
            port=settings.chroma_port,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        _collection = _client.get_or_create_collection(
            name=settings.collection_name,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def chunk_text(text: str, max_chars: int = 1200) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(text):
        chunks.append(text[start : start + max_chars])
        start += max_chars
    return chunks


class IngestBody(BaseModel):
    user_id: int
    text: str
    gender: str | None = None


class IngestResponse(BaseModel):
    chunks_indexed: int


@app.post("/ingest", response_model=IngestResponse)
def ingest(body: IngestBody):
    col = get_collection()
    uid = str(body.user_id)
    try:
        col.delete(where={"user_id": uid})
    except Exception:
        pass
    parts = chunk_text(body.text)
    if not parts:
        raise HTTPException(400, "Empty text after processing")
    ids = [f"{uid}_{uuid.uuid4().hex[:12]}" for _ in parts]
    metadatas: list[dict[str, Any]] = [
        {"user_id": uid, "gender": (body.gender or "unknown").lower()} for _ in parts
    ]
    col.add(ids=ids, documents=parts, metadatas=metadatas)
    return IngestResponse(chunks_indexed=len(parts))


class SimilarBody(BaseModel):
    user_id: int
    query_text: str
    top_k: int = Field(12, ge=1, le=50)
    requester_gender: str | None = None
    exclude_self: bool = True


class SimilarHit(BaseModel):
    user_id: int
    score: float
    snippet: str


class SimilarResponse(BaseModel):
    hits: list[SimilarHit]


@app.post("/similar", response_model=SimilarResponse)
def similar(body: SimilarBody):
    col = get_collection()
    requester = str(body.user_id)
    g = (body.requester_gender or "").lower()
    target_gender: str | None = None
    if g == "male":
        target_gender = "female"
    elif g == "female":
        target_gender = "male"
    if body.exclude_self:
        where = {"user_id": {"$ne": requester}}
    else:
        where = None
    results = col.query(
        query_texts=[body.query_text],
        n_results=body.top_k * 5,
        where=where,
        include=["documents", "metadatas", "distances"],
    )
    hits: list[SimilarHit] = []
    seen: set[str] = set()
    ids_list = results.get("ids") or [[]]
    docs_list = results.get("documents") or [[]]
    dist_list = results.get("distances") or [[]]
    meta_list = results.get("metadatas") or [[]]
    if not ids_list[0]:
        return SimilarResponse(hits=[])
    for rid, doc, dist, meta in zip(
        ids_list[0],
        docs_list[0],
        dist_list[0],
        meta_list[0],
        strict=False,
    ):
        other = (meta or {}).get("user_id")
        if not other or other == requester:
            continue
        meta_g = ((meta or {}).get("gender") or "unknown").lower()
        if target_gender and meta_g != target_gender:
            continue
        if other in seen:
            continue
        seen.add(other)
        # cosine distance from chroma; convert to similarity-ish score
        score = max(0.0, 1.0 - float(dist or 0.0))
        hits.append(SimilarHit(user_id=int(other), score=round(score, 4), snippet=(doc or "")[:400]))
        if len(hits) >= body.top_k:
            break
    hits.sort(key=lambda h: h.score, reverse=True)
    return SimilarResponse(hits=hits)


@app.delete("/users/{user_id}")
def delete_user_vectors(user_id: int):
    col = get_collection()
    uid = str(user_id)
    try:
        col.delete(where={"user_id": uid})
    except Exception:
        pass
    return {"deleted": True, "user_id": user_id}


@app.get("/health")
def health():
    try:
        get_collection()
        return {"status": "ok", "service": "rag"}
    except Exception as e:
        return {"status": "degraded", "error": str(e)}
