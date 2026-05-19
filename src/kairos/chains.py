"""Chain configuration registry."""
from __future__ import annotations
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class ChainConfig:
    name: str
    chain_id: int
    rpc_url: str
    explorer_api: str  # Etherscan v2 unified endpoint
    blockscout_api: str = ""  # No-key fallback (Blockscout v2 REST)
    native_symbol: str = "ETH"


def _rpc(env_key: str, fallback: str) -> str:
    return os.environ.get(env_key, fallback)


CHAINS: dict[str, ChainConfig] = {
    "ethereum": ChainConfig(
        name="ethereum",
        chain_id=1,
        rpc_url=_rpc("KAIROS_RPC_ETHEREUM", "https://ethereum-rpc.publicnode.com"),
        explorer_api="https://api.etherscan.io/v2/api",
        blockscout_api="https://eth.blockscout.com/api/v2",
    ),
    "base": ChainConfig(
        name="base",
        chain_id=8453,
        rpc_url=_rpc("KAIROS_RPC_BASE", "https://base-rpc.publicnode.com"),
        explorer_api="https://api.etherscan.io/v2/api",
        blockscout_api="https://base.blockscout.com/api/v2",
    ),
    "arbitrum": ChainConfig(
        name="arbitrum",
        chain_id=42161,
        rpc_url=_rpc("KAIROS_RPC_ARBITRUM", "https://arbitrum-one-rpc.publicnode.com"),
        explorer_api="https://api.etherscan.io/v2/api",
        blockscout_api="https://arbitrum.blockscout.com/api/v2",
    ),
    "optimism": ChainConfig(
        name="optimism",
        chain_id=10,
        rpc_url=_rpc("KAIROS_RPC_OPTIMISM", "https://optimism-rpc.publicnode.com"),
        explorer_api="https://api.etherscan.io/v2/api",
        blockscout_api="https://explorer.optimism.io/api/v2",
    ),
    "polygon": ChainConfig(
        name="polygon",
        chain_id=137,
        rpc_url=_rpc("KAIROS_RPC_POLYGON", "https://polygon-bor-rpc.publicnode.com"),
        explorer_api="https://api.etherscan.io/v2/api",
        blockscout_api="https://polygon.blockscout.com/api/v2",
        native_symbol="POL",
    ),
}


def get_chain(name: str) -> ChainConfig:
    if name not in CHAINS:
        raise ValueError(f"Unknown chain: {name}. Known: {sorted(CHAINS)}")
    return CHAINS[name]
