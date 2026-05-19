"""Multi-chain onchain data fetcher.

Uses public RPC endpoints (no API key required) for balance + nonce.
Uses Etherscan v2 unified endpoint for transaction history (one API key
covers all major EVM chains: Ethereum, Base, Arbitrum, Optimism, Polygon).

If no Etherscan key is provided, falls back to RPC-only mode (balance and
nonce only, no transaction history).
"""
from __future__ import annotations
import asyncio
import os
from dataclasses import dataclass, field
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from kairos.chains import ChainConfig, get_chain


@dataclass
class Tx:
    hash: str
    block: int
    timestamp: int
    from_addr: str
    to_addr: str
    value_wei: int
    method_id: str
    is_error: bool = False
    chain: str = ""

    @classmethod
    def from_etherscan(cls, item: dict, chain: str) -> "Tx":
        inp = item.get("input", "0x")
        method_id = inp[:10] if inp and len(inp) >= 10 else "0x"
        return cls(
            hash=item["hash"],
            block=int(item.get("blockNumber", 0)),
            timestamp=int(item.get("timeStamp", 0)),
            from_addr=item.get("from", "").lower(),
            to_addr=(item.get("to") or "").lower(),
            value_wei=int(item.get("value", 0)),
            method_id=method_id,
            is_error=item.get("isError") == "1" or item.get("txreceipt_status") == "0",
            chain=chain,
        )


@dataclass
class ChainSnapshot:
    chain: str
    chain_id: int
    address: str
    balance_wei: int = 0
    nonce: int = 0
    txs: list[Tx] = field(default_factory=list)
    rpc_ok: bool = False
    explorer_ok: bool = False
    error: str | None = None


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=8))
async def _rpc_call(client: httpx.AsyncClient, url: str, method: str, params: list) -> Any:
    r = await client.post(
        url,
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
        headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0 (KAIROS)"},
        timeout=15.0,
    )
    r.raise_for_status()
    data = r.json()
    if "error" in data:
        raise RuntimeError(f"RPC error: {data['error']}")
    return data["result"]


async def _fetch_balance_and_nonce(client: httpx.AsyncClient, chain: ChainConfig, address: str) -> tuple[int, int]:
    bal_task = _rpc_call(client, chain.rpc_url, "eth_getBalance", [address, "latest"])
    nonce_task = _rpc_call(client, chain.rpc_url, "eth_getTransactionCount", [address, "latest"])
    bal_hex, nonce_hex = await asyncio.gather(bal_task, nonce_task)
    return int(bal_hex, 16), int(nonce_hex, 16)


async def _fetch_txs_etherscan(
    client: httpx.AsyncClient,
    chain: ChainConfig,
    address: str,
    api_key: str,
    limit: int = 1000,
) -> list[Tx]:
    """Fetch normal txs via Etherscan v2 unified endpoint."""
    params = {
        "chainid": chain.chain_id,
        "module": "account",
        "action": "txlist",
        "address": address,
        "startblock": 0,
        "endblock": 99999999,
        "page": 1,
        "offset": limit,
        "sort": "desc",
        "apikey": api_key,
    }
    r = await client.get(chain.explorer_api, params=params, timeout=20.0)
    r.raise_for_status()
    data = r.json()
    if data.get("status") != "1":
        msg = data.get("message", "")
        # "No transactions found" returns status=0 but is not an error
        if "no transactions" in msg.lower() or "no records" in msg.lower():
            return []
        raise RuntimeError(f"Etherscan error: {msg}")
    return [Tx.from_etherscan(item, chain.name) for item in data.get("result", [])]


async def _fetch_txs_blockscout(
    client: httpx.AsyncClient,
    chain: ChainConfig,
    address: str,
    limit: int = 50,
) -> list[Tx]:
    """Fetch normal txs via Blockscout v2 REST (no API key required).

    Blockscout requires checksummed (EIP-55) address case on some chains,
    and the `filter` param values vary per instance. We pass none and let
    it default (returns all touch).
    """
    if not chain.blockscout_api:
        return []
    from eth_utils import to_checksum_address
    try:
        addr_cs = to_checksum_address(address)
    except Exception:
        addr_cs = address
    url = f"{chain.blockscout_api}/addresses/{addr_cs}/transactions"
    r = await client.get(url, timeout=20.0,
                         follow_redirects=True,
                         headers={"User-Agent": "Mozilla/5.0 (KAIROS)"})
    if r.status_code == 404:
        return []
    r.raise_for_status()
    data = r.json()
    items = data.get("items", [])[:limit]
    out: list[Tx] = []
    for it in items:
        ts_str = it.get("timestamp") or ""
        try:
            from datetime import datetime
            ts = int(datetime.fromisoformat(ts_str.replace("Z", "+00:00")).timestamp())
        except Exception:
            ts = 0
        method = it.get("method") or ""
        to_obj = it.get("to") or {}
        from_obj = it.get("from") or {}
        out.append(Tx(
            hash=it.get("hash", ""),
            block=int(it.get("block", 0) or 0),
            timestamp=ts,
            from_addr=(from_obj.get("hash") or "").lower(),
            to_addr=(to_obj.get("hash") or "").lower(),
            value_wei=int(it.get("value", 0) or 0),
            method_id=(method if method.startswith("0x") else "0x"),
            is_error=(it.get("status") == "error" or it.get("result") == "error"),
            chain=chain.name,
        ))
    return out


async def fetch_chain_snapshot(
    address: str,
    chain_name: str,
    *,
    etherscan_key: str | None = None,
    tx_limit: int = 1000,
) -> ChainSnapshot:
    """Fetch a complete snapshot (balance + nonce + tx history) for one chain.

    Strategy:
      1) RPC for balance/nonce (always).
      2) Etherscan v2 for full tx history if key provided.
      3) Blockscout v2 fallback (no key) — limited to ~50 most recent txs.
    """
    chain = get_chain(chain_name)
    snap = ChainSnapshot(chain=chain.name, chain_id=chain.chain_id, address=address.lower())

    async with httpx.AsyncClient() as client:
        try:
            bal, nonce = await _fetch_balance_and_nonce(client, chain, address)
            snap.balance_wei = bal
            snap.nonce = nonce
            snap.rpc_ok = True
        except Exception as e:
            snap.error = f"rpc: {e}"
            return snap

        if etherscan_key:
            try:
                snap.txs = await _fetch_txs_etherscan(client, chain, address, etherscan_key, limit=tx_limit)
                snap.explorer_ok = True
                return snap
            except Exception as e:
                snap.error = f"etherscan: {e}"
                # fall through to blockscout

        try:
            snap.txs = await _fetch_txs_blockscout(client, chain, address, limit=min(tx_limit, 50))
            if snap.txs:
                snap.explorer_ok = True
        except Exception as e:
            prev = snap.error
            snap.error = f"blockscout: {e}" + (f" | prior {prev}" if prev else "")

    return snap


async def fetch_all_chains(
    address: str,
    chains: list[str] | None = None,
    *,
    etherscan_key: str | None = None,
    tx_limit: int = 1000,
) -> dict[str, ChainSnapshot]:
    """Fetch snapshots from all (or specified) chains in parallel."""
    if chains is None:
        chains = ["ethereum", "base", "arbitrum", "optimism", "polygon"]
    if etherscan_key is None:
        etherscan_key = os.environ.get("KAIROS_ETHERSCAN_API_KEY") or None

    tasks = [
        fetch_chain_snapshot(address, c, etherscan_key=etherscan_key, tx_limit=tx_limit)
        for c in chains
    ]
    results = await asyncio.gather(*tasks, return_exceptions=False)
    return {snap.chain: snap for snap in results}
