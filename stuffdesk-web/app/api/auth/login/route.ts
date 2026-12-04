import 'server-only';
import { cookies } from 'next/headers';
import { z } from 'zod';
import { FrappeError, getFrappeClient } from '@/lib/frappe/client';
import { frappeLoginResponseSchema } from '@/lib/frappe/schemas';
import {
  SESSION_COOKIE_NAME,
  extractMaxAgeFromSetCookie,
  extractSidFromSetCookie,
  signSessionId,
} from '@/lib/frappe/auth';


// Request schema: enforces non-empty usr/pwd and upper bounds to
// prevent oversized payloads (Rule 21).
const loginRequestSchema = z.object({
  usr: z.string().min(1).max(254),
  pwd: z.string().min(1).max(256),
});

export async function POST(request: Request): Promise<Response> {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return Response.json(
      { error: 'Request body must be valid JSON' },
      { status: 400 }
    );
  }

  const parsed = loginRequestSchema.safeParse(body);
  if (!parsed.success) {
    return Response.json(
      { error: 'Invalid credentials payload' },
      { status: 400 }
    );
  }

  try {
    const result = await getFrappeClient().request('/api/method/login', {
      method: 'POST',
      body: parsed.data,
    });

    const loginData = frappeLoginResponseSchema.parse(result.data);

    const sid = extractSidFromSetCookie(result.setCookieHeaders);
    if (!sid) {
      // Frappe responded 2xx but without a sid: this is a server bug,
      // not a user error. Log the real reason server-side, do not
      // leak it to the browser (Rule 14 + Rule 21).
      console.error(
        '[auth/login] Frappe login succeeded without Set-Cookie sid header'
      );
      return Response.json(
        { error: 'Authentication failed' },
        { status: 502 }
      );
    }

    const maxAge = extractMaxAgeFromSetCookie(result.setCookieHeaders);
    const signed = signSessionId(sid);

    const cookieStore = await cookies();
    cookieStore.set({
      name: SESSION_COOKIE_NAME,
      value: signed,
      httpOnly: true,
      secure: process.env.NODE_ENV === 'production',
      sameSite: 'lax',
      path: '/',
      maxAge,
    });

    return Response.json({
      authenticated: true,
      full_name: loginData.full_name,
      home_page: loginData.home_page,
    });
  } catch (err) {
    if (err instanceof z.ZodError) {
      console.error(
        '[auth/login] Frappe response did not match schema',
        err.issues
      );
      return Response.json(
        { error: 'Unexpected response from server' },
        { status: 502 }
      );
    }

    if (err instanceof FrappeError) {
      // Frappe returns 401 for bad credentials. Preserve that for the
      // client so the UI can show "wrong password", but never echo the
      // raw Frappe body (it may include exception IDs / internals).
      const status = err.status === 401 ? 401 : 502;
      console.error('[auth/login] FrappeError', {
        status: err.status,
        endpoint: err.endpoint,
      });
      return Response.json(
        {
          error:
            status === 401
              ? 'Invalid username or password'
              : 'Authentication service unavailable',
        },
        { status }
      );
    }

    console.error('[auth/login] Unexpected error', err);
    return Response.json(
      { error: 'Authentication failed' },
      { status: 500 }
    );
  }
}