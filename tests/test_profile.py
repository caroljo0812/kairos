"""Tests for profile aggregation logic."""
import pytest

from kairos.fetch import ChainSnapshot, Tx
from kairos.profile import (
    _aggregate_activity,
    _aggregate_capital,
    _aggregate_protocols,
    _detect_risk,
    Activity,
)


def make_tx(chain="ethereum", to="0xe592427a0aece92de3edee1f18e0157c05861564", ts=1700000000, is_error=False, value_wei=0):
    return Tx(
        hash="0xabc" + str(ts),
        block=10,
        timestamp=ts,
        from_addr="0xfeedface" + "0" * 32,
        to_addr=to,
        value_wei=value_wei,
        method_id="0x12345678",
        is_error=is_error,
        chain=chain,
    )


def test_aggregate_activity_empty():
    activity, txs = _aggregate_activity([
        ChainSnapshot(chain="ethereum", chain_id=1, address="0xabc"),
    ])
    assert activity.total_txs == 0
    assert activity.success_rate == 1.0
    assert activity.chains_active == []


def test_aggregate_activity_basic():
    snap = ChainSnapshot(chain="ethereum", chain_id=1, address="0xabc")
    snap.txs = [make_tx(ts=1700000000), make_tx(ts=1700100000), make_tx(ts=1700200000, is_error=True)]
    activity, txs = _aggregate_activity([snap])
    assert activity.total_txs == 3
    assert activity.successful_txs == 2
    assert activity.failed_txs == 1
    assert activity.success_rate == pytest.approx(2 / 3)
    assert activity.first_tx_ts == 1700000000
    assert activity.last_tx_ts == 1700200000
    assert "ethereum" in activity.chains_active


def test_aggregate_capital_sums_eth_chains_only():
    snaps = [
        ChainSnapshot(chain="ethereum", chain_id=1, address="0xa", balance_wei=10**18),
        ChainSnapshot(chain="base", chain_id=8453, address="0xa", balance_wei=2 * 10**18),
        ChainSnapshot(chain="polygon", chain_id=137, address="0xa", balance_wei=100 * 10**18),
    ]
    cap = _aggregate_capital(snaps)
    assert cap.native_by_chain["ethereum"] == 1.0
    assert cap.native_by_chain["base"] == 2.0
    assert cap.native_by_chain["polygon"] == 100.0
    # Polygon excluded from ETH equivalent
    assert cap.total_native_eth_equiv == 3.0


def test_aggregate_protocols_counts_correctly():
    txs = [
        make_tx(to="0xe592427a0aece92de3edee1f18e0157c05861564"),  # Uniswap V3 (eth)
        make_tx(to="0xe592427a0aece92de3edee1f18e0157c05861564"),
        make_tx(to="0x87870bca3f3fd6335c3f4ce8392d69350b4fa4e2"),  # Aave V3 (eth)
        make_tx(to="0x0000000000000000000000000000000000000000"),  # unknown
    ]
    protocols, cats, narratives = _aggregate_protocols(txs)
    names = [p.name for p in protocols]
    assert any("Uniswap" in n for n in names)
    assert any("Aave" in n for n in names)
    # Most-common ordering
    assert protocols[0].interactions == 2
    assert "dex" in cats
    assert "lending" in cats
    assert "DeFi trader" in narratives
    assert "DeFi lender" in narratives


def test_detect_risk_high_failure():
    a = Activity(total_txs=20, successful_txs=10, failed_txs=10, success_rate=0.5, age_days=200)
    risk = _detect_risk(a)
    assert risk.high_failure_rate is True
    assert any("failure rate" in n for n in risk.notes)


def test_detect_risk_new_wallet():
    a = Activity(total_txs=5, success_rate=1.0, age_days=10)
    risk = _detect_risk(a)
    assert risk.new_wallet is True


def test_detect_risk_dormant():
    a = Activity(total_txs=10, success_rate=1.0, age_days=400, dormant_days=200)
    risk = _detect_risk(a)
    assert risk.long_dormancy is True
