import { z } from 'zod';

// Zod schemas for Frappe API responses.
// Every schema MUST match a response body that was captured with curl
// against the live Frappe v16 instance on stuffdesk.localhost.
// Unverified endpoints have no schema here — they will be added only
// after their real response is captured (Rule 4: no guessing Frappe).

// Verified 2026-12-04 against GET /api/method/ping
export const frappePingResponseSchema = z.object({
  message: z.literal('pong'),
});

// Verified 2026-12-04 against POST /api/method/login
export const frappeLoginResponseSchema = z.object({
  message: z.string(),
  home_page: z.string(),
  full_name: z.string(),
});

// Verified 2026-12-04 against GET /api/method/frappe.auth.get_logged_user
// WITH a valid sid cookie. Without a cookie this endpoint returns a
// PermissionError body (non-2xx) — the BFF handles that as
// "not authenticated" before this schema is ever applied.
export const frappeSessionResponseSchema = z.object({
  message: z.string(),
});

export type FrappePingResponse = z.infer<typeof frappePingResponseSchema>;
export type FrappeLoginResponse = z.infer<typeof frappeLoginResponseSchema>;
export type FrappeSessionResponse = z.infer<typeof frappeSessionResponseSchema>;