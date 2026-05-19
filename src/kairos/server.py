"""FastAPI server exposing the KAIROS context API.

Endpoints:
  GET  /                     — service metadata
  GET  /health               — liveness
  GET  /chains               — list supported chains
  GET  /profile/{address}    — structured wallet memory profile (JSON)
  GET  /biography/{address}  — natural-language 2-paragraph biography
  GET  /context/{address}    — combined profile + biography (one call)

Query params on profile/biography/context:
  chains: comma-separated list (default: ethereum,base,arbitrum,optimism,polygon)
  fresh:  true/false (skip cache)
  tx_limit: int (default 1000, max 5000)
"""
from __future__ import annotations
import os
import time
from typing import Any

from eth_utils import is_address
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pathlib import Path

from kairos import __version__
from kairos.biography import generate_biography
from kairos.cache import get_cache
from kairos.chains import CHAINS
from kairos.profile import build_profile

app = FastAPI(
    title="KAIROS",
    description="Onchain Memory & Context Engine for Wallets",
    version=__version__,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

cache = get_cache()


def _validate_address(addr: str) -> str:
    if not is_address(addr):
        raise HTTPException(status_code=400, detail=f"Invalid EVM address: {addr}")
    return addr.lower()


def _parse_chains(chains: str | None) -> list[str]:
    if not chains:
        return list(CHAINS.keys())
    requested = [c.strip().lower() for c in chains.split(",") if c.strip()]
    unknown = [c for c in requested if c not in CHAINS]
    if unknown:
        raise HTTPException(status_code=400, detail=f"Unknown chains: {unknown}. Supported: {sorted(CHAINS)}")
    return requested


@app.get("/")
async def root() -> dict[str, Any]:
    return {
        "name": "KAIROS",
        "version": __version__,
        "description": "Onchain Memory & Context Engine for Wallets",
        "biographer": {
            "default_provider": "mimo",
            "default_model": "mimo-v2.5-pro",
            "active_provider": os.environ.get("KAIROS_LLM_PROVIDER", "mimo"),
            "active_model": os.environ.get("KAIROS_LLM_MODEL") or "mimo-v2.5-pro",
        },
        "endpoints": [
            "/health",
            "/chains",
            "/provider",
            "/profile/{address}",
            "/biography/{address}",
            "/context/{address}",
            "/demo",
        ],
        "supported_chains": list(CHAINS.keys()),
    }


@app.get("/provider")
async def provider_info() -> dict[str, Any]:
    """Inspect which LLM provider/model the biographer is currently using."""
    provider = os.environ.get("KAIROS_LLM_PROVIDER", "mimo").lower()
    api_key_set = bool(os.environ.get("KAIROS_LLM_API_KEY"))
    base_url = os.environ.get("KAIROS_LLM_BASE_URL") or None
    model = os.environ.get("KAIROS_LLM_MODEL") or (
        "mimo-v2.5-pro" if provider in ("mimo", "gateway") else "gpt-4o-mini"
    )
    # Effective behavior: if no key (and not gateway), we fall back to mock.
    effective = provider
    if provider != "gateway" and provider != "mock" and not api_key_set:
        effective = "mock"
    return {
        "configured_provider": provider,
        "configured_model": model,
        "configured_base_url": base_url,
        "api_key_present": api_key_set,
        "effective_provider": effective,
        "default_provider": "mimo",
        "default_model": "mimo-v2.5-pro",
        "supported_providers": ["mimo", "openai", "together", "gateway", "mock"],
    }


_DEMO_PATH = Path(__file__).resolve().parents[2] / "demo" / "index.html"


@app.get("/demo")
async def demo() -> FileResponse:
    if not _DEMO_PATH.exists():
        raise HTTPException(status_code=404, detail="demo not bundled")
    return FileResponse(_DEMO_PATH, media_type="text/html")


@app.get("/health")
async def health() -> dict[str, Any]:
    return {"ok": True, "ts": int(time.time())}


@app.get("/chains")
async def chains_list() -> dict[str, Any]:
    return {
        "chains": [
            {"name": c.name, "chain_id": c.chain_id, "native_symbol": c.native_symbol}
            for c in CHAINS.values()
        ]
    }


@app.get("/profile/{address}")
async def get_profile(
    address: str,
    chains: str | None = Query(default=None),
    fresh: bool = Query(default=False),
    tx_limit: int = Query(default=1000, ge=10, le=5000),
) -> JSONResponse:
    addr = _validate_address(address)
    chain_list = _parse_chains(chains)
    cache_key = f"profile:{addr}:{','.join(sorted(chain_list))}:{tx_limit}"

    if not fresh:
        cached = cache.get(cache_key)
        if cached:
            return JSONResponse(content=cached, headers={"X-KAIROS-Cache": "HIT"})

    try:
        profile = await build_profile(addr, chain_list, tx_limit=tx_limit)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Profile build failed: {e}") from e

    payload = profile.to_dict()
    cache.set(cache_key, payload)
    return JSONResponse(content=payload, headers={"X-KAIROS-Cache": "MISS"})


@app.get("/biography/{address}")
async def get_biography(
    address: str,
    chains: str | None = Query(default=None),
    fresh: bool = Query(default=False),
    tx_limit: int = Query(default=1000, ge=10, le=5000),
) -> dict[str, Any]:
    addr = _validate_address(address)
    chain_list = _parse_chains(chains)
    cache_key = f"bio:{addr}:{','.join(sorted(chain_list))}:{tx_limit}"

    if not fresh:
        cached = cache.get(cache_key)
        if cached:
            return cached

    try:
        profile = await build_profile(addr, chain_list, tx_limit=tx_limit)
        bio = await generate_biography(profile)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Biography generation failed: {e}") from e

    payload = {
        "address": addr,
        "biography": bio,
        "generated_at": int(time.time()),
        "provider": os.environ.get("KAIROS_LLM_PROVIDER", "mimo"),
        "model": os.environ.get("KAIROS_LLM_MODEL") or "mimo-v2.5-pro",
    }
    cache.set(cache_key, payload)
    return payload


@app.get("/context/{address}")
async def get_context(
    address: str,
    chains: str | None = Query(default=None),
    fresh: bool = Query(default=False),
    tx_limit: int = Query(default=1000, ge=10, le=5000),
) -> dict[str, Any]:
    addr = _validate_address(address)
    chain_list = _parse_chains(chains)
    cache_key = f"ctx:{addr}:{','.join(sorted(chain_list))}:{tx_limit}"

    if not fresh:
        cached = cache.get(cache_key)
        if cached:
            return cached

    try:
        profile = await build_profile(addr, chain_list, tx_limit=tx_limit)
        bio = await generate_biography(profile)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Context build failed: {e}") from e

    payload = {
        "address": addr,
        "profile": profile.to_dict(),
        "biography": bio,
        "generated_at": int(time.time()),
        "provider": os.environ.get("KAIROS_LLM_PROVIDER", "mimo"),
        "model": os.environ.get("KAIROS_LLM_MODEL") or "mimo-v2.5-pro",
    }
    cache.set(cache_key, payload)
    return payload


def serve():
    """CLI entry: uvicorn kairos.server:app."""
    import uvicorn

    host = os.environ.get("KAIROS_HOST", "0.0.0.0")
    port = int(os.environ.get("KAIROS_PORT", "8080"))
    uvicorn.run("kairos.server:app", host=host, port=port, reload=False)
