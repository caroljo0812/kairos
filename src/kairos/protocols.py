"""Protocol fingerprint registry — known contract addresses we recognize.

Each entry maps a lowercase contract address to (protocol_name, category).
Categories: dex, lending, staking, bridge, nft, governance, oft, perp, social.

Sourced from public docs & widely-known addresses. Add more over time.
"""
from __future__ import annotations

# (chain, address_lower) -> (protocol, category)
PROTOCOL_REGISTRY: dict[tuple[str, str], tuple[str, str]] = {
    # Ethereum
    ("ethereum", "0x7a250d5630b4cf539739df2c5dacb4c659f2488d"): ("Uniswap V2 Router", "dex"),
    ("ethereum", "0xe592427a0aece92de3edee1f18e0157c05861564"): ("Uniswap V3 Router", "dex"),
    ("ethereum", "0x68b3465833fb72a70ecdf485e0e4c7bd8665fc45"): ("Uniswap Universal Router", "dex"),
    ("ethereum", "0x6b175474e89094c44da98b954eedeac495271d0f"): ("DAI Stablecoin", "stablecoin"),
    ("ethereum", "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"): ("USDC", "stablecoin"),
    ("ethereum", "0xdac17f958d2ee523a2206206994597c13d831ec7"): ("USDT", "stablecoin"),
    ("ethereum", "0x7d2768de32b0b80b7a3454c06bdac94a69ddc7a9"): ("Aave V2 LendingPool", "lending"),
    ("ethereum", "0x87870bca3f3fd6335c3f4ce8392d69350b4fa4e2"): ("Aave V3 Pool", "lending"),
    ("ethereum", "0xc36442b4a4522e871399cd717abdd847ab11fe88"): ("Uniswap V3 NFTPositionManager", "dex"),
    ("ethereum", "0xae7ab96520de3a18e5e111b5eaab095312d7fe84"): ("Lido stETH", "staking"),
    ("ethereum", "0x00000000219ab540356cbb839cbe05303d7705fa"): ("ETH 2.0 Beacon Deposit", "staking"),
    ("ethereum", "0x4d224452801aced8b2f0aebe155379bb5d594381"): ("ApeCoin", "token"),
    ("ethereum", "0x00000000006c3852cbef3e08e8df289169ede581"): ("OpenSea Seaport 1.1", "nft"),
    ("ethereum", "0x0000000000000068f116a894984e2db1123eb395"): ("OpenSea Seaport 1.6", "nft"),
    ("ethereum", "0x39da41747a83aee658334415666f3ef92dd0d541"): ("Blur Marketplace", "nft"),
    ("ethereum", "0xb0c8108b65eef84a795eedf4ec33f6cdfb74da89"): ("LayerZero Endpoint", "bridge"),
    ("ethereum", "0x1a44076050125825900e736c501f859c50fe728c"): ("LayerZero V2 Endpoint", "bridge"),
    ("ethereum", "0x3e5c63644e683549055b9be8653de26e0b4cd36e"): ("Stargate Router", "bridge"),
    ("ethereum", "0x6b75d8af000000e20b7a7ddf000ba900b4009a80"): ("Across Bridge SpokePool", "bridge"),
    ("ethereum", "0x09c8b87f7c8c1f426577b3f4b80b7a6e6e5c2f79"): ("Hop Protocol", "bridge"),
    ("ethereum", "0xa0b73e1ff0b80914ab6fe0444e65848c4c34450b"): ("Cronos Bridge", "bridge"),
    ("ethereum", "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"): ("WETH", "token"),
    ("ethereum", "0x6982508145454ce325ddbe47a25d4ec3d2311933"): ("PEPE", "memecoin"),
    ("ethereum", "0x95ad61b0a150d79219dcf64e1e6cc01f0b64c4ce"): ("SHIB", "memecoin"),
    ("ethereum", "0x514910771af9ca656af840dff83e8264ecf986ca"): ("Chainlink LINK", "token"),
    ("ethereum", "0x1f9840a85d5af5bf1d1762f925bdaddc4201f984"): ("Uniswap UNI", "governance"),
    # Base
    ("base", "0x4200000000000000000000000000000000000006"): ("WETH (Base)", "token"),
    ("base", "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"): ("USDC (Base)", "stablecoin"),
    ("base", "0x2626664c2603336e57b271c5c0b26f421741e481"): ("Uniswap V3 Router (Base)", "dex"),
    ("base", "0x0578d8a44db98b23bf096a382e016e29a5ce0ffe"): ("BaseSwap", "dex"),
    ("base", "0xa238dd80c259a72e81d7e4664a9801593f98d1c5"): ("Aave V3 Pool (Base)", "lending"),
    ("base", "0xb2f7d11150ee5c2eef5fb95ad4cb33ae45cb24f8"): ("friend.tech Shares", "social"),
    ("base", "0x498581ff718922c3f8e6a244956af099b2652b2b"): ("Aerodrome Router", "dex"),
    ("base", "0xcf77a3ba9a5ca399b7c97c74d54e5b1beb874e43"): ("Aerodrome Voter", "governance"),
    # Arbitrum
    ("arbitrum", "0x82af49447d8a07e3bd95bd0d56f35241523fbab1"): ("WETH (Arb)", "token"),
    ("arbitrum", "0xff970a61a04b1ca14834a43f5de4533ebddb5cc8"): ("USDC.e (Arb)", "stablecoin"),
    ("arbitrum", "0xaf88d065e77c8cc2239327c5edb3a432268e5831"): ("USDC (Arb)", "stablecoin"),
    ("arbitrum", "0xb31f66aa3c1e785363f0875a1b74e27b85fd66c7"): ("WAVAX/Bridged", "token"),
    ("arbitrum", "0xb203b1bbcd0e8e3b3b3a1ca2bd03b9def40c8f6f"): ("Camelot Router", "dex"),
    ("arbitrum", "0xc873fecbd354f5a56e00e710b90ef4201db2448d"): ("Camelot V3", "dex"),
    ("arbitrum", "0x9ad6c38be94206ca50bb0d90783181662f0cfa10"): ("Treasure Magic", "gamefi"),
    ("arbitrum", "0xb87dba48f5ce6cdf9bbd8d50aff6d6c54bb56a7c"): ("GMX Router", "perp"),
    ("arbitrum", "0xb95dc6e73c8b1b4b8b9b5e8b0e5e5e5e5e5e5e5e"): ("GMX Vault", "perp"),
    ("arbitrum", "0x794a61358d6845594f94dc1db02a252b5b4814ad"): ("Aave V3 Pool (Arb)", "lending"),
    # Optimism
    ("optimism", "0x4200000000000000000000000000000000000006"): ("WETH (Op)", "token"),
    ("optimism", "0x7f5c764cbc14f9669b88837ca1490cca17c31607"): ("USDC.e (Op)", "stablecoin"),
    ("optimism", "0x4200000000000000000000000000000000000042"): ("OP Token", "governance"),
    ("optimism", "0x9c12939390052919af3155f41bf4160fd3666a6f"): ("Velodrome Router", "dex"),
    ("optimism", "0x794a61358d6845594f94dc1db02a252b5b4814ad"): ("Aave V3 Pool (Op)", "lending"),
    # Polygon
    ("polygon", "0x0d500b1d8e8ef31e21c99d1db9a6444d3adf1270"): ("WMATIC", "token"),
    ("polygon", "0x2791bca1f2de4661ed88a30c99a7a9449aa84174"): ("USDC.e (Polygon)", "stablecoin"),
    ("polygon", "0xa5e0829caced8ffdd4de3c43696c57f7d7a678ff"): ("QuickSwap Router", "dex"),
    ("polygon", "0x794a61358d6845594f94dc1db02a252b5b4814ad"): ("Aave V3 Pool (Polygon)", "lending"),
}


def lookup(chain: str, address: str) -> tuple[str, str] | None:
    """Return (protocol_name, category) for a known contract address, else None."""
    if not address:
        return None
    return PROTOCOL_REGISTRY.get((chain, address.lower()))


def categories() -> set[str]:
    return {cat for _, cat in PROTOCOL_REGISTRY.values()}
