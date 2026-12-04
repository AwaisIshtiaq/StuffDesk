import 'server-only';
import { createHmac, timingSafeEqual } from 'node:crypto';

// Signed session-cookie helpers.
// Cookie value format: "<frappe_sid>.<hmac_sha256_hex_of_sid>"
// The HMAC uses SESSION_COOKIE_SECRET from .env.local, so the cookie
// cannot be forged or tampered with, and the raw Frappe sid stays
// inside an httpOnly cookie (Master Prompt §6).

const DEFAULT_MAX_AGE_SECONDS = 8 * 60 * 60;
const MIN_SECRET_LENGTH = 32;

export const SESSION_COOKIE_NAME = 'stuffdesk_session';

function getSecret(): string {
  const secret = process.env.SESSION_COOKIE_SECRET;
  if (!secret || secret.length < MIN_SECRET_LENGTH) {
    throw new Error(
      'SESSION_COOKIE_SECRET must be set to at least 32 characters'
    );
  }
  return secret;
}

export function signSessionId(sid: string): string {
  if (sid.length === 0) {
    throw new Error('signSessionId: sid must not be empty');
  }
  const hmac = createHmac('sha256', getSecret()).update(sid).digest('hex');
  return `${sid}.${hmac}`;
}

export function verifySessionCookie(value: string): string | null {
  const dot = value.lastIndexOf('.');
  if (dot <= 0 || dot === value.length - 1) {
    return null;
  }
  const sid = value.slice(0, dot);
  const signature = value.slice(dot + 1);

  if (sid.length === 0 || !/^[0-9a-f]+$/i.test(signature)) {
    return null;
  }

  const expected = createHmac('sha256', getSecret()).update(sid).digest('hex');
  if (signature.length !== expected.length) {
    return null;
  }

  try {
    const sigBuf = Buffer.from(signature, 'hex');
    const expBuf = Buffer.from(expected, 'hex');
    if (!timingSafeEqual(sigBuf, expBuf)) {
      return null;
    }
  } catch {
    return null;
  }

  return sid;
}

export function extractSidFromSetCookie(
  setCookieHeaders: string[]
): string | null {
  for (const header of setCookieHeaders) {
    const match = header.match(/(?:^|;\s*)sid=([^;]+)/);
    if (match) {
      return match[1];
    }
  }
  return null;
}

export function extractMaxAgeFromSetCookie(
  setCookieHeaders: string[]
): number {
  for (const header of setCookieHeaders) {
    const match = header.match(/;\s*Max-Age=(\d+)/i);
    if (match) {
      return parseInt(match[1], 10);
    }
  }
  return DEFAULT_MAX_AGE_SECONDS;
}