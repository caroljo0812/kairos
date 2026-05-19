/**
 * KAIROS JavaScript/TypeScript SDK — thin client for the KAIROS context API.
 *
 * Works in Node.js (>=18) and modern browsers. Zero dependencies.
 *
 * Usage:
 *   import { KairosClient } from '@kairos/sdk';
 *   const k = new KairosClient({ baseUrl: 'http://localhost:8080' });
 *   const ctx = await k.context('0xd8da6bf26964af9d7eed9e03e53415d37aa96045');
 *   console.log(ctx.biography);
 */

const SDK_VERSION = '0.1.0';

export interface KairosOptions {
  baseUrl?: string;
  apiKey?: string;
  timeoutMs?: number;
  fetchImpl?: typeof fetch;
}

export interface QueryOptions {
  chains?: string[];
  fresh?: boolean;
  txLimit?: number;
}

export interface ProfileResponse {
  address: string;
  chains_queried: string[];
  activity: {
    total_txs: number;
    successful_txs: number;
    failed_txs: number;
    success_rate: number;
    age_days: number | null;
    days_active: number;
    dormant_days: number | null;
    chains_active: string[];
    hour_distribution: Record<string, number>;
    first_tx_ts: number | null;
    last_tx_ts: number | null;
  };
  capital: {
    native_by_chain: Record<string, number>;
    total_native_eth_equiv: number;
  };
  protocols: Array<{
    name: string;
    category: string;
    chain: string;
    interactions: number;
  }>;
  categories: Record<string, number>;
  narratives: string[];
  risk: {
    high_failure_rate: boolean;
    only_recent_activity: boolean;
    long_dormancy: boolean;
    new_wallet: boolean;
    notes: string[];
  };
  raw_chain_status: Record<string, { rpc_ok: boolean; explorer_ok: boolean; error: string | null }>;
}

export interface BiographyResponse {
  address: string;
  biography: string;
  generated_at: number;
  provider: string;
}

export interface ContextResponse {
  address: string;
  profile: ProfileResponse;
  biography: string;
  generated_at: number;
  provider: string;
}

export class KairosClient {
  private readonly baseUrl: string;
  private readonly apiKey?: string;
  private readonly timeoutMs: number;
  private readonly fetchImpl: typeof fetch;

  constructor(opts: KairosOptions = {}) {
    this.baseUrl = (opts.baseUrl || 'https://api.kairos.fyi').replace(/\/+$/, '');
    this.apiKey = opts.apiKey;
    this.timeoutMs = opts.timeoutMs ?? 60_000;
    this.fetchImpl = opts.fetchImpl ?? fetch;
  }

  private buildHeaders(): Record<string, string> {
    const h: Record<string, string> = {
      'User-Agent': `kairos-sdk-js/${SDK_VERSION}`,
      Accept: 'application/json',
    };
    if (this.apiKey) h['Authorization'] = `Bearer ${this.apiKey}`;
    return h;
  }

  private buildQuery(opts: QueryOptions = {}): string {
    const parts: string[] = [];
    if (opts.chains && opts.chains.length) parts.push(`chains=${encodeURIComponent(opts.chains.join(','))}`);
    if (opts.fresh) parts.push('fresh=true');
    if (opts.txLimit) parts.push(`tx_limit=${opts.txLimit}`);
    return parts.length ? '?' + parts.join('&') : '';
  }

  private async request<T>(path: string): Promise<T> {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), this.timeoutMs);
    try {
      const r = await this.fetchImpl(`${this.baseUrl}${path}`, {
        headers: this.buildHeaders(),
        signal: ctrl.signal,
      });
      if (!r.ok) {
        let body = '';
        try { body = await r.text(); } catch { /* ignore */ }
        throw new Error(`KAIROS HTTP ${r.status}: ${body || r.statusText}`);
      }
      return (await r.json()) as T;
    } finally {
      clearTimeout(timer);
    }
  }

  async health(): Promise<{ ok: boolean; ts: number }> {
    return this.request('/health');
  }

  async chains(): Promise<{ chains: Array<{ name: string; chain_id: number; native_symbol: string }> }> {
    return this.request('/chains');
  }

  async profile(address: string, opts: QueryOptions = {}): Promise<ProfileResponse> {
    return this.request(`/profile/${address}${this.buildQuery(opts)}`);
  }

  async biography(address: string, opts: QueryOptions = {}): Promise<BiographyResponse> {
    return this.request(`/biography/${address}${this.buildQuery(opts)}`);
  }

  async context(address: string, opts: QueryOptions = {}): Promise<ContextResponse> {
    return this.request(`/context/${address}${this.buildQuery(opts)}`);
  }
}

export default KairosClient;
