"""Matching microservice: combines profile data with RAG similarity scores."""
from __future__ import annotations

from typing import Annotated, Any

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings

app = FastAPI(title="Matrimonial Matching Service", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
security = HTTPBearer()


class Settings(BaseSettings):
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    auth_service_url: str = "http://auth-service:8001"
    profile_service_url: str = "http://profile-service:8002"
    rag_service_url: str = "http://rag-service:8003"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()


def decode_user_id(creds: Annotated[HTTPAuthorizationCredentials, Depends(security)]) -> int:
    try:
        payload = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return int(payload.get("sub"))
    except (JWTError, TypeError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")


def build_query_text(me: dict[str, Any] | None) -> str:
    if not me:
        return ""
    parts = [
        me.get("gender") or "",
        me.get("religion") or "",
        me.get("district") or "",
        me.get("education") or "",
        me.get("occupation") or "",
        me.get("age_or_dob") or "",
        (me.get("extra") or {}).get("preferences") or "",
        me.get("bio_raw_text") or "",
    ]
    return "\n".join(p for p in parts if p)


class MatchHighlight(BaseModel):
    key: str
    label: str
    value: str


class MatchPersonal(BaseModel):
    highlights: list[MatchHighlight] = Field(default_factory=list)
    contact_email: str | None = None


class MatchCard(BaseModel):
    user_id: int
    rag_score: float
    religion: str | None = None
    district: str | None = None
    education: str | None = None
    occupation: str | None = None
    age_or_dob: str | None = None
    gender: str | None = None
    highlights: list[MatchHighlight] = Field(default_factory=list)
    personal: MatchPersonal | None = None
    viewer_verified: bool = False


async def fetch_viewer_verified(authorization: str | None) -> bool:
    if not authorization:
        return False
    base = settings.auth_service_url.rstrip("/")
    async with httpx.AsyncClient(timeout=15.0) as client:
        r = await client.get(f"{base}/me", headers={"Authorization": authorization})
    if r.status_code >= 400:
        return False
    return bool((r.json() or {}).get("is_verified"))


@app.get("/health")
def health():
    return {"status": "ok", "service": "matching"}


@app.get("/matches", response_model=list[MatchCard])
async def matches(
    user_id: Annotated[int, Depends(decode_user_id)],
    creds: Annotated[HTTPAuthorizationCredentials, Depends(security)],
):
    base_p = settings.profile_service_url.rstrip("/")
    base_r = settings.rag_service_url.rstrip("/")
    viewer_verified = await fetch_viewer_verified(f"Bearer {creds.credentials}")
    async with httpx.AsyncClient(timeout=60.0) as client:
        pr = await client.get(f"{base_p}/internal/profile/{user_id}")
        me = pr.json()
        if pr.status_code >= 400 or not me:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Complete your profile first")
        query_text = build_query_text(me)
        if len(query_text.strip()) < 20:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "Add more biodata or profile details before matching.",
            )
        rag_payload = {
            "user_id": user_id,
            "query_text": query_text,
            "top_k": 15,
            "requester_gender": me.get("gender"),
        }
        rr = await client.post(f"{base_r}/similar", json=rag_payload)
        if rr.status_code >= 400:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, rr.text)
        hits = rr.json().get("hits") or []
        if not hits:
            return []
        cr = await client.post(
            f"{base_p}/internal/match-cards",
            json={"hits": hits, "viewer_verified": viewer_verified, "locale": "en"},
        )
        if cr.status_code >= 400:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, cr.text)
        return cr.json()
