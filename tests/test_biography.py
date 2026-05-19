"""Tests for biography mock generator and MiMo provider routing."""
import os
from unittest.mock import patch, AsyncMock

import pytest

from kairos.biography import (
    _mock_biography,
    _call_mimo,
    _call_gateway,
    generate_biography,
)
from kairos.profile import (
    Activity,
    Capital,
    ProtocolHit,
    RiskSignals,
    WalletProfile,
)


def make_profile(**kw):
    defaults = dict(
        address="0xabc",
        chains_queried=["ethereum"],
        activity=Activity(total_txs=120, successful_txs=118, failed_txs=2, success_rate=0.983,
                          age_days=400, days_active=80, chains_active=["ethereum", "base"]),
        capital=Capital(native_by_chain={"ethereum": 1.5, "base": 0.5}, total_native_eth_equiv=2.0),
        protocols=[
            ProtocolHit(name="Uniswap V3 Router", category="dex", chain="ethereum", interactions=40),
            ProtocolHit(name="Aave V3 Pool", category="lending", chain="ethereum", interactions=12),
        ],
        categories={"dex": 40, "lending": 12},
        narratives=["DeFi trader", "DeFi lender"],
        risk=RiskSignals(notes=[]),
        raw_chain_status={"ethereum": {"rpc_ok": True, "explorer_ok": True, "error": None}},
    )
    defaults.update(kw)
    return WalletProfile(**defaults)


def test_mock_biography_two_paragraphs():
    p = make_profile()
    bio = _mock_biography(p)
    paras = bio.split("\n\n")
    assert len(paras) == 2


def test_mock_biography_cites_numbers():
    p = make_profile()
    bio = _mock_biography(p)
    assert "120" in bio  # total tx
    assert "400" in bio  # age days
    assert "Uniswap" in bio


def test_mock_biography_handles_empty_activity():
    p = make_profile(
        activity=Activity(),
        protocols=[],
        categories={},
        narratives=[],
        capital=Capital(),
    )
    bio = _mock_biography(p)
    assert len(bio.split("\n\n")) == 2
    assert "general EVM usage" in bio


@pytest.mark.asyncio
async def test_generate_biography_falls_back_to_mock_when_no_key():
    p = make_profile()
    # Default provider is mimo, but no KAIROS_LLM_API_KEY → mock fallback.
    with patch.dict(os.environ, {}, clear=False):
        os.environ.pop("KAIROS_LLM_API_KEY", None)
        os.environ.pop("KAIROS_LLM_PROVIDER", None)
        bio = await generate_biography(p)
    assert len(bio.split("\n\n")) == 2


@pytest.mark.asyncio
async def test_mimo_provider_defaults_to_v25_pro_model():
    """MiMo branch must default to mimo-v2.5-pro and the MiMo Orbit base URL."""
    p = make_profile()
    captured = {}

    async def fake_openai(profile, *, api_key, model, base_url):
        captured["api_key"] = api_key
        captured["model"] = model
        captured["base_url"] = base_url
        return "P1.\n\nP2."

    with patch("kairos.biography._call_openai", new=fake_openai):
        bio = await _call_mimo(p, api_key="k_test", model="", base_url=None)

    assert bio == "P1.\n\nP2."
    assert captured["model"] == "mimo-v2.5-pro"
    assert captured["base_url"] == "https://api.xiaomimimo.com"
    assert captured["api_key"] == "k_test"


@pytest.mark.asyncio
async def test_mimo_provider_respects_model_override():
    p = make_profile()
    captured = {}

    async def fake_openai(profile, *, api_key, model, base_url):
        captured["model"] = model
        return "P1.\n\nP2."

    with patch("kairos.biography._call_openai", new=fake_openai):
        await _call_mimo(p, api_key="k", model="mimo-v2.5", base_url=None)

    assert captured["model"] == "mimo-v2.5"


@pytest.mark.asyncio
async def test_generate_biography_routes_mimo_when_key_set():
    p = make_profile()
    captured = {}

    async def fake_mimo(profile, *, api_key, model, base_url):
        captured["called"] = True
        captured["model"] = model
        captured["base_url"] = base_url
        return "Para 1.\n\nPara 2."

    with patch.dict(os.environ, {
        "KAIROS_LLM_PROVIDER": "mimo",
        "KAIROS_LLM_API_KEY": "k_real",
    }, clear=False):
        os.environ.pop("KAIROS_LLM_MODEL", None)
        os.environ.pop("KAIROS_LLM_BASE_URL", None)
        with patch("kairos.biography._call_mimo", new=fake_mimo):
            bio = await generate_biography(p)

    assert captured.get("called") is True
    assert bio == "Para 1.\n\nPara 2."


@pytest.mark.asyncio
async def test_gateway_provider_requires_base_url():
    p = make_profile()
    with pytest.raises(ValueError, match="KAIROS_LLM_BASE_URL"):
        await _call_gateway(p, api_key="", model="mimo-v2.5-pro", base_url=None)


@pytest.mark.asyncio
async def test_gateway_provider_passes_model_through():
    p = make_profile()
    captured = {}

    async def fake_openai(profile, *, api_key, model, base_url):
        captured["model"] = model
        captured["base_url"] = base_url
        return "G1.\n\nG2."

    with patch("kairos.biography._call_openai", new=fake_openai):
        await _call_gateway(
            p, api_key="", model="mimo-v2.5-pro", base_url="http://127.0.0.1:20128"
        )

    assert captured["model"] == "mimo-v2.5-pro"
    assert captured["base_url"] == "http://127.0.0.1:20128"

