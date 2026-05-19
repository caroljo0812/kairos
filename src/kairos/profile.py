"""Build a structured wallet memory profile from raw onchain snapshots.

The profile is the canonical context object dApps query — it captures:
  - identity (address, ens-style preview, age in days)
  - capital (multi-chain native balance)
  - activity (tx counts, success rate, last seen, hours-of-day pattern)
  - protocols used (deduped, ranked by interaction count)
  - categories touched (dex / lending / staking / nft / bridge / perp / social)
  - narrative exposure (memecoin, gamefi, stablecoin, governance)
  - risk signals (high-failure rate, contract-only, dormancy)

This is what gets serialized to JSON for the API and fed to the LLM for
biography generation.
"""
from __future__ import annotations
import asyncio
import os
from collections import Counter
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone

from kairos.fetch import ChainSnapshot, Tx, fetch_all_chains
from kairos.protocols import lookup as protocol_lookup


@dataclass
class Activity:
    total_txs: int = 0
    successful_txs: int = 0
    failed_txs: int = 0
    success_rate: float = 1.0
    first_tx_ts: int | None = None
    last_tx_ts: int | None = None
    age_days: int | None = None
    days_active: int = 0
    dormant_days: int | None = None
    chains_active: list[str] = field(default_factory=list)
    hour_distribution: dict[int, int] = field(default_factory=dict)


@dataclass
class Capital:
    native_by_chain: dict[str, float] = field(default_factory=dict)
    total_native_eth_equiv: float = 0.0


@dataclass
class ProtocolHit:
    name: str
    category: str
    chain: str
    interactions: int


@dataclass
class RiskSignals:
    high_failure_rate: bool = False
    only_recent_activity: bool = False
    long_dormancy: bool = False
    new_wallet: bool = False
    notes: list[str] = field(default_factory=list)


@dataclass
class WalletProfile:
    address: str
    chains_queried: list[str]
    activity: Activity
    capital: Capital
    protocols: list[ProtocolHit]
    categories: dict[str, int]
    narratives: list[str]
    risk: RiskSignals
    raw_chain_status: dict[str, dict[str, bool | str | None]]

    def to_dict(self) -> dict:
        d = asdict(self)
        # int keys in hour_distribution must become str for JSON
        d["activity"]["hour_distribution"] = {
            str(k): v for k, v in self.activity.hour_distribution.items()
        }
        return d


def _aggregate_activity(snaps: list[ChainSnapshot]) -> tuple[Activity, list[Tx]]:
    all_txs: list[Tx] = []
    chains_active: list[str] = []
    for s in snaps:
        if s.txs:
            chains_active.append(s.chain)
        all_txs.extend(s.txs)

    activity = Activity(chains_active=chains_active)
    if not all_txs:
        return activity, all_txs

    activity.total_txs = len(all_txs)
    activity.failed_txs = sum(1 for t in all_txs if t.is_error)
    activity.successful_txs = activity.total_txs - activity.failed_txs
    activity.success_rate = activity.successful_txs / activity.total_txs if activity.total_txs else 1.0

    timestamps = [t.timestamp for t in all_txs if t.timestamp]
    if timestamps:
        activity.first_tx_ts = min(timestamps)
        activity.last_tx_ts = max(timestamps)
        now = int(datetime.now(timezone.utc).timestamp())
        activity.age_days = (now - activity.first_tx_ts) // 86400
        activity.dormant_days = (now - activity.last_tx_ts) // 86400
        days = {datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d") for ts in timestamps}
        activity.days_active = len(days)

    hours = Counter(datetime.fromtimestamp(t.timestamp, timezone.utc).hour for t in all_txs if t.timestamp)
    activity.hour_distribution = dict(hours)

    return activity, all_txs


def _aggregate_capital(snaps: list[ChainSnapshot]) -> Capital:
    cap = Capital()
    total = 0.0
    for s in snaps:
        eth_equiv = s.balance_wei / 10**18
        cap.native_by_chain[s.chain] = round(eth_equiv, 6)
        # Polygon native (POL) is not ETH; treat as separate. For "ETH-equiv"
        # we sum only EVM-ETH chains. Polygon contributes 0 to the equivalent.
        if s.chain != "polygon":
            total += eth_equiv
    cap.total_native_eth_equiv = round(total, 6)
    return cap


def _aggregate_protocols(all_txs: list[Tx]) -> tuple[list[ProtocolHit], dict[str, int], list[str]]:
    """Identify protocols touched by matching `to` against the registry."""
    counter: Counter[tuple[str, str, str]] = Counter()
    cat_counter: Counter[str] = Counter()

    for tx in all_txs:
        if not tx.to_addr:
            continue
        hit = protocol_lookup(tx.chain, tx.to_addr)
        if hit:
            name, category = hit
            counter[(name, category, tx.chain)] += 1
            cat_counter[category] += 1

    protocols = [
        ProtocolHit(name=name, category=cat, chain=chain, interactions=n)
        for (name, cat, chain), n in counter.most_common()
    ]
    categories = dict(cat_counter)

    # Map categories to higher-level narratives
    narrative_map = {
        "dex": "DeFi trader",
        "lending": "DeFi lender",
        "staking": "ETH staker",
        "perp": "perpetuals trader",
        "nft": "NFT collector",
        "bridge": "cross-chain user",
        "memecoin": "memecoin holder",
        "gamefi": "gamefi participant",
        "social": "SocialFi user",
        "governance": "governance participant",
        "stablecoin": "stablecoin holder",
    }
    narratives = [narrative_map[c] for c in categories if c in narrative_map]
    return protocols, categories, narratives


def _detect_risk(activity: Activity) -> RiskSignals:
    risk = RiskSignals()
    if activity.total_txs >= 10 and activity.success_rate < 0.8:
        risk.high_failure_rate = True
        risk.notes.append(f"failure rate {(1 - activity.success_rate) * 100:.0f}%")
    if activity.age_days is not None and activity.age_days < 30:
        risk.new_wallet = True
        risk.notes.append(f"wallet only {activity.age_days} days old")
    if activity.dormant_days is not None and activity.dormant_days > 180:
        risk.long_dormancy = True
        risk.notes.append(f"dormant {activity.dormant_days} days")
    if activity.age_days and activity.last_tx_ts and activity.first_tx_ts:
        recent_window = activity.last_tx_ts - activity.first_tx_ts
        if recent_window < 30 * 86400 and activity.age_days > 90:
            risk.only_recent_activity = True
            risk.notes.append("activity confined to a short window")
    return risk


async def build_profile(
    address: str,
    chains: list[str] | None = None,
    *,
    etherscan_key: str | None = None,
    tx_limit: int = 1000,
) -> WalletProfile:
    """Fetch onchain data and synthesize a structured wallet memory profile."""
    addr = address.lower()
    if etherscan_key is None:
        etherscan_key = os.environ.get("KAIROS_ETHERSCAN_API_KEY") or None

    snapshots = await fetch_all_chains(addr, chains, etherscan_key=etherscan_key, tx_limit=tx_limit)
    snap_list = list(snapshots.values())

    activity, all_txs = _aggregate_activity(snap_list)
    capital = _aggregate_capital(snap_list)
    protocols, categories, narratives = _aggregate_protocols(all_txs)
    risk = _detect_risk(activity)

    raw_status = {
        s.chain: {"rpc_ok": s.rpc_ok, "explorer_ok": s.explorer_ok, "error": s.error}
        for s in snap_list
    }

    return WalletProfile(
        address=addr,
        chains_queried=list(snapshots.keys()),
        activity=activity,
        capital=capital,
        protocols=protocols,
        categories=categories,
        narratives=narratives,
        risk=risk,
        raw_chain_status=raw_status,
    )
