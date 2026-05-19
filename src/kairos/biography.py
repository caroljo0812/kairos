"""Biography generator — turns a structured WalletProfile into a 2-paragraph
human-readable narrative via an LLM.

Default biographer: **Xiaomi MiMo v2.5 Pro** (mimo-v2.5-pro). MiMo is a
reasoning-strong, code-and-narrative-tuned LLM well suited to converting
structured onchain telemetry into a factual biography paragraph. The provider
defaults are tuned for it; other providers stay available as drop-in swaps.

Supports multiple providers, configured via env:
  KAIROS_LLM_PROVIDER = mimo | openai | together | gateway | mock
  KAIROS_LLM_API_KEY  = <provider key>
  KAIROS_LLM_MODEL    = <model name, default mimo-v2.5-pro for mimo>
  KAIROS_LLM_BASE_URL = <override base url, optional>

The 'mock' provider produces a deterministic biography without calling out —
useful for tests and offline demos.

The 'gateway' provider talks to a local OpenAI-compatible gateway (e.g. an
internal Hermes/LiteLLM proxy) and lets you route to any model the gateway
exposes (cx/gpt-5.5, kr/claude-opus-4.7, openrouter/*, etc.).
"""
from __future__ import annotations
import os
from dataclasses import asdict
from typing import Any

import httpx

from kairos.profile import WalletProfile


SYSTEM_PROMPT = """You are KAIROS, a context engine that writes concise,
factual biographies of crypto wallet addresses based on structured onchain
data. Each biography MUST be exactly two paragraphs:

Paragraph 1 — the wallet's identity and history: how long they've been
active, which chains they use, what kind of capital they hold, what
narrative arc emerges from their behavior.

Paragraph 2 — their current behavior and signals: what protocols they
touch most, what categories define them, any risk or notable patterns,
and a forward-looking note about what dApps should know to give them a
context-aware experience.

Rules:
- Be specific. Cite numbers (tx counts, days, balances) from the data.
- Do NOT invent protocols, balances, or activity not present in the data.
- Do NOT use phrases like "this wallet might" or "could be" when the data
  is concrete. Stay factual.
- Tone: professional, direct, slightly observational. No marketing hype.
- Output ONLY the two paragraphs. No headers, no preamble, no markdown.
"""


def _profile_to_user_prompt(profile: WalletProfile) -> str:
    p = profile.to_dict()
    top_protocols = p["protocols"][:8]
    return f"""Onchain memory profile for address {p['address']}:

Chains queried: {', '.join(p['chains_queried'])}

Activity:
- Total transactions observed: {p['activity']['total_txs']}
- Successful: {p['activity']['successful_txs']}, failed: {p['activity']['failed_txs']}
- Success rate: {p['activity']['success_rate'] * 100:.1f}%
- First seen: {p['activity']['first_tx_ts']}, last seen: {p['activity']['last_tx_ts']}
- Wallet age (days): {p['activity']['age_days']}
- Days with activity: {p['activity']['days_active']}
- Days dormant since last tx: {p['activity']['dormant_days']}
- Active on chains: {', '.join(p['activity']['chains_active']) or 'none'}

Capital (native token by chain):
{p['capital']['native_by_chain']}
Total ETH-equivalent: {p['capital']['total_native_eth_equiv']}

Top protocols touched (name, category, chain, interactions):
{top_protocols}

Category breakdown: {p['categories']}
Narrative tags: {', '.join(p['narratives']) or 'none'}

Risk signals: {p['risk']}

Write the two-paragraph biography now."""


def _mock_biography(profile: WalletProfile) -> str:
    p = profile
    age = p.activity.age_days or 0
    chains = ", ".join(p.activity.chains_active) or "none observed"
    total_native = p.capital.total_native_eth_equiv
    proto_names = [pr.name for pr in p.protocols[:5]]
    cats = sorted(p.categories.keys())
    risk_note = "; ".join(p.risk.notes) or "no major risk signals"

    para1 = (
        f"The address {p.address} has been onchain for {age} days "
        f"with {p.activity.total_txs} observed transactions across {chains}. "
        f"It holds approximately {total_native:.4f} ETH equivalent in native "
        f"balance and has been active on {len(p.activity.chains_active)} chain(s). "
        f"The interaction history points to a profile shaped by "
        f"{', '.join(p.narratives) if p.narratives else 'general EVM usage'}."
    )

    para2 = (
        f"Current behavior centers on {', '.join(proto_names) if proto_names else 'no recognized protocols'}, "
        f"spanning categories {', '.join(cats) if cats else 'none'}. "
        f"Success rate sits at {p.activity.success_rate * 100:.1f}% across "
        f"{p.activity.days_active} active days. Risk: {risk_note}. "
        f"dApps should treat this wallet as a "
        f"{'high-context' if p.activity.total_txs > 50 else 'newer'} user "
        f"and surface flows aligned with {cats[0] if cats else 'general DeFi'}."
    )

    return f"{para1}\n\n{para2}"


async def _call_openai(profile: WalletProfile, *, api_key: str, model: str, base_url: str | None) -> str:
    url = (base_url or "https://api.openai.com").rstrip("/") + "/v1/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": _profile_to_user_prompt(profile)},
        ],
        "temperature": 0.4,
        "max_tokens": 600,
    }
    async with httpx.AsyncClient() as client:
        r = await client.post(
            url,
            json=payload,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            timeout=60.0,
        )
        r.raise_for_status()
        data = r.json()
        return data["choices"][0]["message"]["content"].strip()


async def _call_together(profile: WalletProfile, *, api_key: str, model: str) -> str:
    return await _call_openai(
        profile,
        api_key=api_key,
        model=model or "meta-llama/Llama-3.3-70B-Instruct-Turbo",
        base_url="https://api.together.xyz",
    )


async def _call_mimo(profile: WalletProfile, *, api_key: str, model: str, base_url: str | None) -> str:
    """Call Xiaomi MiMo (default biographer).

    MiMo Orbit exposes an OpenAI-compatible chat endpoint. We default to
    ``mimo-v2.5-pro`` which is the reasoning-tuned variant best suited for
    structured-input → narrative-output tasks like onchain biographies.
    """
    return await _call_openai(
        profile,
        api_key=api_key,
        model=model or "mimo-v2.5-pro",
        base_url=base_url or "https://api.xiaomimimo.com",
    )


async def _call_gateway(profile: WalletProfile, *, api_key: str, model: str, base_url: str | None) -> str:
    """Call any OpenAI-compatible gateway (Hermes/LiteLLM/internal proxy).

    Useful when MiMo-Pro is fronted by a gateway alongside other models.
    Pass model id verbatim (e.g. ``mimo-v2.5-pro``, ``cx/gpt-5.5``,
    ``kr/claude-opus-4.7``).
    """
    if not base_url:
        raise ValueError("KAIROS_LLM_BASE_URL is required for the gateway provider")
    return await _call_openai(
        profile,
        api_key=api_key or "sk-gateway-noauth",
        model=model or "mimo-v2.5-pro",
        base_url=base_url,
    )


async def generate_biography(
    profile: WalletProfile,
    *,
    provider: str | None = None,
    api_key: str | None = None,
    model: str | None = None,
    base_url: str | None = None,
) -> str:
    """Generate a 2-paragraph biography for a wallet profile.

    Returns plain text. Provider defaults are pulled from environment.
    Default provider is **mimo** (Xiaomi MiMo v2.5 Pro). Falls back to the
    deterministic mock generator when no API key is configured so the
    service stays fully runnable offline.
    """
    provider = (provider or os.environ.get("KAIROS_LLM_PROVIDER", "mimo")).lower()
    api_key = api_key or os.environ.get("KAIROS_LLM_API_KEY") or ""
    model = model or os.environ.get("KAIROS_LLM_MODEL") or ""
    base_url = base_url or os.environ.get("KAIROS_LLM_BASE_URL") or None

    if provider == "mock":
        return _mock_biography(profile)

    # Gateway provider only needs base_url; everything else needs an api_key.
    if provider != "gateway" and not api_key:
        return _mock_biography(profile)

    if provider == "mimo":
        return await _call_mimo(profile, api_key=api_key, model=model, base_url=base_url)
    if provider == "openai":
        return await _call_openai(
            profile, api_key=api_key, model=model or "gpt-4o-mini", base_url=base_url
        )
    if provider == "together":
        return await _call_together(profile, api_key=api_key, model=model)
    if provider == "gateway":
        return await _call_gateway(profile, api_key=api_key, model=model, base_url=base_url)

    raise ValueError(f"Unknown LLM provider: {provider}")
