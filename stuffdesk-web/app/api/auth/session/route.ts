import 'server-only';
import { cookies } from 'next/headers';
import { z } from 'zod';
import { FrappeError, getFrappeClient } from '@/lib/frappe/client';
import { frappeSessionResponseSchema } from '@/lib/frappe/schemas';
import { SESSION_COOKIE_NAME, verifySessionCookie } from '@/lib/frappe/auth';


// Frappe returns this when an anonymous or expired session calls a
// method that requires login. It is a normal "you are not logged in"
// signal, not a server failure.
const UNAUTHENTICATED_STATUSES = new Set([401, 403, 417]);

export async function GET(): Promise<Response> {
  const cookieStore = await cookies();
  const raw = cookieStore.get(SESSION_COOKIE_NAME)?.value;

  if (!raw) {
    return Response.json({ authenticated: false });
  }

  const sid = verifySessionCookie(raw);
  if (!sid) {
    // Tampered or stale cookie (e.g. secret rotated). Not an error;
    // just tell the client to log in again. Clear it proactively so
    // the browser stops sending a cookie we will keep rejecting.
    cookieStore.delete(SESSION_COOKIE_NAME);
    return Response.json({ authenticated: false });
  }

  try {
    const result = await getFrappeClient().request(
      '/api/method/frappe.auth.get_logged_user',
      { cookie: `sid=${sid}` }
    );

    const parsed = frappeSessionResponseSchema.parse(result.data);

    // Defensive: Frappe should never return "Guest" here for a valid
    // sid, but if it ever does, treat it as unauthenticated rather
    // than passing a fake user to the client.
    if (parsed.message === 'Guest') {
      cookieStore.delete(SESSION_COOKIE_NAME);
      return Response.json({ authenticated: false });
    }

    return Response.json({
      authenticated: true,
      user: parsed.message,
    });
  } catch (err) {
    if (err instanceof FrappeError) {
      if (UNAUTHENTICATED_STATUSES.has(err.status)) {
        // The sid is well-formed but Frappe no longer accepts it
        // (expired, revoked, or the user changed). Clear the cookie.
        cookieStore.delete(SESSION_COOKIE_NAME);
        return Response.json({ authenticated: false });
      }
      console.error('[auth/session] FrappeError', {
        status: err.status,
        endpoint: err.endpoint,
      });
      return Response.json(
        { error: 'Session service unavailable' },
        { status: 502 }
      );
    }

    if (err instanceof z.ZodError) {
      console.error(
        '[auth/session] Frappe response did not match schema',
        err.issues
      );
      return Response.json(
        { error: 'Unexpected response from server' },
        { status: 502 }
      );
    }

    console.error('[auth/session] Unexpected error', err);
    return Response.json(
      { error: 'Session check failed' },
      { status: 500 }
    );
  }
}