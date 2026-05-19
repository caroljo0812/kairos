"""Tests for biography mock generator."""
import pytest

from kairos.biography import _mock_biography, generate_biography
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
    # No KAIROS_LLM_API_KEY in env, default provider mock
    bio = await generate_biography(p)
    assert len(bio.split("\n\n")) == 2
