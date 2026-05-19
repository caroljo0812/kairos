"""Tests for HTTP API surface."""
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    from kairos.server import app
    return TestClient(app)


def test_root(client):
    r = client.get("/")
    assert r.status_code == 200
    body = r.json()
    assert body["name"] == "KAIROS"
    assert "supported_chains" in body
    assert "ethereum" in body["supported_chains"]
    # MiMo v2.5 Pro must be advertised as the default biographer.
    assert body["biographer"]["default_provider"] == "mimo"
    assert body["biographer"]["default_model"] == "mimo-v2.5-pro"


def test_provider_endpoint_advertises_mimo_default(client, monkeypatch):
    monkeypatch.delenv("KAIROS_LLM_PROVIDER", raising=False)
    monkeypatch.delenv("KAIROS_LLM_MODEL", raising=False)
    monkeypatch.delenv("KAIROS_LLM_API_KEY", raising=False)
    monkeypatch.delenv("KAIROS_LLM_BASE_URL", raising=False)
    r = client.get("/provider")
    assert r.status_code == 200
    info = r.json()
    assert info["default_provider"] == "mimo"
    assert info["default_model"] == "mimo-v2.5-pro"
    assert info["configured_provider"] == "mimo"
    assert info["configured_model"] == "mimo-v2.5-pro"
    assert info["api_key_present"] is False
    # No key → effective falls back to mock so we never blow up offline.
    assert info["effective_provider"] == "mock"
    assert "gateway" in info["supported_providers"]


def test_provider_endpoint_with_real_key(client, monkeypatch):
    monkeypatch.setenv("KAIROS_LLM_PROVIDER", "mimo")
    monkeypatch.setenv("KAIROS_LLM_API_KEY", "k_test")
    monkeypatch.setenv("KAIROS_LLM_MODEL", "mimo-v2.5-pro")
    r = client.get("/provider")
    assert r.status_code == 200
    info = r.json()
    assert info["api_key_present"] is True
    assert info["effective_provider"] == "mimo"


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_chains(client):
    r = client.get("/chains")
    assert r.status_code == 200
    chains = r.json()["chains"]
    names = {c["name"] for c in chains}
    assert {"ethereum", "base", "arbitrum", "optimism", "polygon"}.issubset(names)


def test_invalid_address_returns_400(client):
    r = client.get("/profile/notanaddress")
    assert r.status_code == 400


def test_unknown_chain_returns_400(client):
    r = client.get("/profile/0xd8da6bf26964af9d7eed9e03e53415d37aa96045?chains=solana")
    assert r.status_code == 400
