"""Tests for protocol fingerprint registry."""
from kairos.protocols import lookup, PROTOCOL_REGISTRY, categories


def test_uniswap_v3_router_ethereum_recognized():
    hit = lookup("ethereum", "0xe592427a0aece92de3edee1f18e0157c05861564")
    assert hit is not None
    name, cat = hit
    assert "uniswap" in name.lower()
    assert cat == "dex"


def test_unknown_address_returns_none():
    assert lookup("ethereum", "0x0000000000000000000000000000000000000001") is None


def test_lookup_is_case_insensitive():
    upper = lookup("ethereum", "0xE592427A0AECE92DE3EDEE1F18E0157C05861564")
    lower = lookup("ethereum", "0xe592427a0aece92de3edee1f18e0157c05861564")
    assert upper == lower


def test_lookup_empty_address():
    assert lookup("ethereum", "") is None
    assert lookup("ethereum", None) is None  # type: ignore


def test_categories_present():
    cats = categories()
    assert "dex" in cats
    assert "lending" in cats
    assert "stablecoin" in cats


def test_unknown_chain_returns_none():
    assert lookup("solana", "0xe592427a0aece92de3edee1f18e0157c05861564") is None


def test_registry_keys_lowercase():
    for (chain, addr), _ in PROTOCOL_REGISTRY.items():
        assert addr == addr.lower(), f"non-lower address: {addr}"
        assert chain == chain.lower()
