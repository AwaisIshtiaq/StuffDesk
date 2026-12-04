import 'server-only';
import { request } from 'undici';

// Server-side Frappe HTTP client using undici.request().
// undici is used instead of global fetch because fetch strips the
// Host header (per HTTP spec), which breaks Frappe's site routing.
// undici.request() preserves Host, allowing multi-site routing.
// Returns unvalidated data; callers MUST Zod-validate before use.

const DEFAULT_TIMEOUT_MS = 30_000;

interface FrappeConfig {
  baseUrl: string;
  siteHost: string;
}

export interface FrappeRequestOptions {
  method?: 'GET' | 'POST';
  body?: Record<string, unknown>;
  cookie?: string;
  timeoutMs?: number;
}

export interface FrappeResult {
  status: number;
  setCookieHeaders: string[];
  data: unknown;
}

export class FrappeError extends Error {
  readonly endpoint: string;
  readonly status: number;
  readonly body: unknown;

  constructor(endpoint: string, status: number, body: unknown) {
    super(`Frappe request ${endpoint} failed with status ${status}`);
    this.name = 'FrappeError';
    this.endpoint = endpoint;
    this.status = status;
    this.body = body;
  }
}

function loadConfig(): FrappeConfig {
  const baseUrl = process.env.FRAPPE_URL;
  const siteHost = process.env.FRAPPE_SITE_HOST;

  if (!baseUrl) {
    throw new Error('Missing required env var: FRAPPE_URL');
  }
  if (!siteHost) {
    throw new Error('Missing required env var: FRAPPE_SITE_HOST');
  }

  return { baseUrl, siteHost };
}

function parseBody(text: string): unknown {
  if (text.length === 0) return null;
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

function normalizeSetCookie(raw: string | string[] | undefined): string[] {
  if (raw === undefined) return [];
  if (Array.isArray(raw)) return raw;
  return [raw];
}

class FrappeClient {
  async request(
    endpoint: string,
    options: FrappeRequestOptions = {}
  ): Promise<FrappeResult> {
    const { baseUrl, siteHost } = loadConfig();
    const method = options.method ?? 'GET';
    const timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS;

    const headers: Record<string, string> = {
      Host: siteHost,
      Accept: 'application/json',
    };
    if (options.body) {
      headers['Content-Type'] = 'application/json';
    }
    if (options.cookie) {
      headers.Cookie = options.cookie;
    }

    const signal = AbortSignal.timeout(timeoutMs);

    try {
      const res = await request(baseUrl + endpoint, {
        method,
        headers,
        body: options.body ? JSON.stringify(options.body) : undefined,
        signal,
        headersTimeout: timeoutMs,
        bodyTimeout: timeoutMs,
      });

      const text = await res.body.text();
      const data = parseBody(text);
      const setCookieHeaders = normalizeSetCookie(res.headers['set-cookie']);

      if (res.statusCode < 200 || res.statusCode >= 300) {
        throw new FrappeError(endpoint, res.statusCode, data);
      }

      return { status: res.statusCode, setCookieHeaders, data };
    } catch (err) {
      if (err instanceof FrappeError) {
        throw err;
      }
      // Network failure or timeout — wrap as FrappeError with status 0
      // so callers have a uniform error type (Rule 14: real cause kept
      // in .body for server-side logging).
      throw new FrappeError(endpoint, 0, err);
    }
  }
}

let singleton: FrappeClient | null = null;

export function getFrappeClient(): FrappeClient {
  if (!singleton) {
    singleton = new FrappeClient();
  }
  return singleton;
}