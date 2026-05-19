# KAIROS Python SDK

Thin async client for the [KAIROS](https://github.com/yourorg/kairos) context API.

## Install

```bash
pip install kairos-sdk
```

## Usage

```python
import asyncio
from kairos_sdk import KairosClient

async def main():
    async with KairosClient(base_url="http://localhost:8080") as k:
        # Combined profile + biography
        ctx = await k.context("0xd8da6bf26964af9d7eed9e03e53415d37aa96045")
        print(ctx["biography"])

asyncio.run(main())
```

## API

- `await k.health()` — service liveness
- `await k.chains()` — supported chains
- `await k.profile(address)` — structured wallet memory profile
- `await k.biography(address)` — natural-language 2-paragraph biography
- `await k.context(address)` — both in one call (recommended)

All methods accept `chains=["ethereum","base"]`, `fresh=True`, and `tx_limit=1000`.

## Auth

Set `api_key` in the constructor or `KAIROS_API_KEY` env var. Public KAIROS endpoints are open; rate-limited tiers require a key.
