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
