# KAIROS

> Onchain Memory & Context Engine for Wallets — biographied by **Xiaomi MiMo v2.5 Pro**.

Every wallet has a story. KAIROS reads onchain history across multiple EVM chains, builds a structured memory profile, and uses **MiMo v2.5 Pro** to turn that telemetry into a human-readable biography. dApps query KAIROS for context-aware UX: "this wallet is a high-volume DeFi trader on Base who staked 12 days ago" instead of treating every connect as a cold start.

## Demo

![KAIROS landing page with the MiMo v2.5 Pro badge](assets/demo-landing.png)

A live wallet lookup (vitalik.eth on Base) — biography, identity stats, narratives, top protocols, and native balances. The biography is fronted by `mimo-v2.5-pro` (falls back to a deterministic mock generator when no API key is configured, so the demo runs offline).

![KAIROS lookup result for vitalik.eth — biography, identity, narratives, top protocols](assets/demo-lookup.png)


```
0xd8da6bf26964af9d7eed9e03e53415d37aa96045

  → 4 chains active, 200 txs, 9.06 ETH equiv
  → Top protocols: Uniswap V3 (Base), USDC, Aave V3
  → Narratives: DeFi trader · stablecoin holder
  → Risk: no major signals
  → Biography: "The address has been onchain for 183 days …
                 Current behavior centers on Uniswap V3 …"
```

## Why

Wallets are stateful. dApps treat them as cold UUIDs. KAIROS is the missing context layer:

- **Personalized onboarding** — surface the right product on first connect.
- **Trust signaling** — flag fresh wallets, dormant accounts, high-failure addresses.
- **Cross-chain identity** — one query, behavior across 5+ chains.
- **Narrative routing** — DeFi traders see DeFi flows, NFT collectors see NFT flows.
- **Open SDK** — drop-in for any wallet, dApp, or agent.

## Powered by Xiaomi MiMo v2.5 Pro

The biography layer defaults to **`mimo-v2.5-pro`** through Xiaomi's MiMo Orbit
OpenAI-compatible API. MiMo's reasoning training makes it strong at the exact
shape of work KAIROS needs: take a structured wallet profile (200+ fields) and
emit a factual, two-paragraph biography that cites real numbers without
hallucinating protocols.

```bash
KAIROS_LLM_PROVIDER=mimo
KAIROS_LLM_MODEL=mimo-v2.5-pro          # default
KAIROS_LLM_API_KEY=mimo_xxx             # from platform.xiaomimimo.com
# optional override:
KAIROS_LLM_BASE_URL=https://api.xiaomimimo.com
```

Other providers (`openai`, `together`, `gateway`, `mock`) are drop-in swaps —
the prompt and provider routing are model-agnostic. The `gateway` provider
points at any local OpenAI-compatible proxy so you can route MiMo + other
models through one URL.

Inspect the active biographer at runtime:

```bash
curl http://localhost:8080/provider
# {"configured_provider":"mimo","configured_model":"mimo-v2.5-pro",
#  "effective_provider":"mimo","api_key_present":true,...}
```

## What you get

- `GET /profile/{address}` — structured JSON: activity, capital, protocols, categories, narratives, risk
- `GET /biography/{address}` — natural-language 2-paragraph autobio (LLM-generated)
- `GET /context/{address}` — both in one call (recommended for dApps)
- Python SDK (`kairos-sdk`)
- TypeScript SDK (`@kairos/sdk`)
- Browser demo at `/demo`

## Architecture

```
┌─────────────┐
│   Wallet    │ 0xd8da...
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────────────────────┐
│              KAIROS Context Engine                  │
│                                                     │
│  ┌───────────┐   ┌──────────┐   ┌──────────────────┐│
│  │  fetch    │──▶│ profile  │──▶│   biography      ││
│  │  RPC +    │   │ aggregate│   │   MiMo v2.5 Pro  ││
│  │  explorer │   │  enrich  │   │   (default)      ││
│  └───────────┘   └──────────┘   └──────────────────┘│
│        │              │                 │           │
│        ▼              ▼                 ▼           │
│   eth_getBalance  protocols.py    mimo │ openai │   │
│   txlist          (registry)      together │       │
│   (Etherscan v2,                  gateway │ mock   │
│    Blockscout v2)                                   │
└─────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────┐
│      JSON profile + 2-paragraph biography           │
└─────────────────────────────────────────────────────┘
       │
       ▼
   dApp / Agent / Frontend
```

## Quickstart

### Run the API

```bash
git clone https://github.com/yourorg/kairos
cd kairos
python -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'

# (optional) drop your Etherscan v2 key + LLM key into .env
cp .env.example .env

# serve
kairos serve
# → http://localhost:8080  (demo at /demo)
```

### CLI

```bash
kairos profile 0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045
kairos bio     0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045
```

### Python SDK

```python
import asyncio
from kairos_sdk import KairosClient

async def main():
    async with KairosClient(base_url="http://localhost:8080") as k:
        ctx = await k.context("0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045")
        print(ctx["biography"])

asyncio.run(main())
```

### TypeScript SDK

```ts
import { KairosClient } from '@kairos/sdk';

const k = new KairosClient({ baseUrl: 'http://localhost:8080' });
const ctx = await k.context('0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045');
console.log(ctx.biography);
console.log(ctx.profile.narratives); // ["DeFi trader", "stablecoin holder"]
```

## Profile shape

```json
{
  "address": "0xd8da...",
  "chains_queried": ["ethereum", "base", "arbitrum", "optimism", "polygon"],
  "activity": {
    "total_txs": 200,
    "successful_txs": 197,
    "failed_txs": 3,
    "success_rate": 0.985,
    "age_days": 183,
    "days_active": 47,
    "dormant_days": 2,
    "chains_active": ["ethereum", "base", "arbitrum", "polygon"],
    "hour_distribution": {"14": 22, "15": 18, ...},
    "first_tx_ts": 1763800000,
    "last_tx_ts": 1779100000
  },
  "capital": {
    "native_by_chain": {"ethereum": 5.67, "base": 3.12, ...},
    "total_native_eth_equiv": 9.06
  },
  "protocols": [
    {"name": "Uniswap V3 Router (Base)", "category": "dex", "chain": "base", "interactions": 17}
  ],
  "categories": {"dex": 17, "stablecoin": 2},
  "narratives": ["DeFi trader", "stablecoin holder"],
  "risk": {
    "high_failure_rate": false,
    "long_dormancy": false,
    "new_wallet": false,
    "notes": []
  }
}
```

## Configuration

Environment variables (or `.env`):

| Var | Default | Purpose |
|---|---|---|
| `KAIROS_RPC_<CHAIN>` | publicnode.com | RPC URL per chain |
| `KAIROS_ETHERSCAN_API_KEY` | none | Full tx history (5000/day free tier) |
| `KAIROS_LLM_PROVIDER` | `mimo` | `mimo` (default), `openai`, `together`, `gateway`, `mock` |
| `KAIROS_LLM_API_KEY` | none | LLM provider key (MiMo Orbit key when provider=mimo) |
| `KAIROS_LLM_MODEL` | `mimo-v2.5-pro` | model name |
| `KAIROS_LLM_BASE_URL` | provider default | override for gateway / self-hosted MiMo |
| `KAIROS_CACHE_TTL_SECONDS` | `3600` | response cache TTL |
| `KAIROS_CACHE_DIR` | none | enable disk cache |
| `KAIROS_HOST` | `0.0.0.0` | server host |
| `KAIROS_PORT` | `8080` | server port |

Without an Etherscan key, KAIROS automatically falls back to Blockscout v2 for tx history (no key required, ~50 most recent txs per chain).

Without an LLM key, the biography uses a deterministic mock generator that still cites real data — useful for tests, demos, and offline dev.

## Supported chains

| Chain | Chain ID | RPC | Explorer |
|---|---|---|---|
| Ethereum | 1 | publicnode | etherscan + blockscout |
| Base | 8453 | publicnode | etherscan + blockscout |
| Arbitrum | 42161 | publicnode | etherscan + blockscout |
| Optimism | 10 | publicnode | etherscan + blockscout |
| Polygon | 137 | publicnode | etherscan + blockscout |

Add a chain by editing `src/kairos/chains.py`. Add a protocol by editing `src/kairos/protocols.py`.

## Tests

```bash
pytest -q
```

23 tests across profile aggregation, protocol registry, biography generation, and HTTP API surface.

## Roadmap

- ENS / Farcaster / Lens identity resolution
- Token-balance enrichment (top ERC-20 holdings)
- NFT collection signals
- Behavior clustering (DCA pattern, MEV, sniping, bridging cadence)
- Subscription tier with vector-search across millions of profiles
- WebSocket subscriptions for real-time wallet event streams

## License

MIT — see `LICENSE`.
