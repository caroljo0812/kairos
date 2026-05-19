# @kairos/sdk

Thin TypeScript/JavaScript client for the [KAIROS](https://github.com/yourorg/kairos) context API.

## Install

```bash
npm install @kairos/sdk
```

## Usage

```ts
import { KairosClient } from '@kairos/sdk';

const k = new KairosClient({ baseUrl: 'http://localhost:8080' });

const ctx = await k.context('0xd8da6bf26964af9d7eed9e03e53415d37aa96045');
console.log(ctx.biography);          // 2-paragraph natural-language bio
console.log(ctx.profile.narratives); // ["DeFi trader", "stablecoin holder", ...]
```

## API

- `k.health()` — service liveness
- `k.chains()` — supported chains
- `k.profile(addr, opts?)` — structured wallet memory profile
- `k.biography(addr, opts?)` — natural-language biography
- `k.context(addr, opts?)` — both in one call (recommended)

`opts` shape: `{ chains?: string[], fresh?: boolean, txLimit?: number }`.

## Auth

Pass `apiKey` in the constructor for paid tiers. Public endpoints are open with rate-limit.

```ts
const k = new KairosClient({ apiKey: process.env.KAIROS_API_KEY });
```

Works in Node 18+ and modern browsers. Zero runtime dependencies.
