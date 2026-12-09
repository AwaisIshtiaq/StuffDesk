import 'server-only';
import { cookies } from 'next/headers';
import { z } from 'zod';
import { FrappeError, getFrappeClient } from '@/lib/frappe/client';
import { myProfileResponseSchema } from '@/lib/frappe/schemas';
import { SESSION_COOKIE_NAME, verifySessionCookie } from '@/lib/frappe/auth';

// Same set of statuses that mean "not authenticated" throughout the
// BFF layer. Frappe returns PermissionError for these from
// @require_roles and from no-employee-record cases.
const UNAUTHENTICATED_STATUSES = new Set([401, 403, 417]);

export async function GET(): Promise<Response> {
  const cookieStore = await cookies();
  const raw = cookieStore.get(SESSION_COOKIE_NAME)?.value;

  if (!raw) {
    return Response.json(
      { error: 'Not authenticated' },
      { status: 401 }
    );
  }

  const sid = verifySessionCookie(raw);
  if (!sid) {
    // Tampered or stale cookie (e.g. secret rotated).
    cookieStore.delete(SESSION_COOKIE_NAME);
    return Response.json(
      { error: 'Not authenticated' },
      { status: 401 }
    );
  }

  try {
    const result = await getFrappeClient().request(
      '/api/method/stuffdesk.stuffdesk.api.me.get_my_profile',
      { cookie: `sid=${sid}` }
    );

    const parsed = myProfileResponseSchema.parse(result.data);

    return Response.json(parsed.message);
  } catch (err) {
    if (err instanceof FrappeError) {
      if (UNAUTHENTICATED_STATUSES.has(err.status)) {
        // Could be: expired sid, missing Employee record, or the
        // user lost the Employee role. Clear the cookie only when
        // it was an authentication failure (401). For 403 we leave
        // the session alone — the user is logged in, just not
        // entitled to a profile yet (HR has not created the record).
        if (err.status === 401) {
          cookieStore.delete(SESSION_COOKIE_NAME);
        }
        return Response.json(
          {
            error:
              err.status === 401
                ? 'Not authenticated'
                : 'No Employee profile is linked to your account',
          },
          { status: err.status }
        );
      }
      console.error('[me/profile] FrappeError', {
        status: err.status,
        endpoint: err.endpoint,
      });
      return Response.json(
        { error: 'Profile service unavailable' },
        { status: 502 }
      );
    }

    if (err instanceof z.ZodError) {
      console.error(
        '[me/profile] Frappe response did not match schema',
        err.issues
      );
      return Response.json(
        { error: 'Unexpected response from server' },
        { status: 502 }
      );
    }

    console.error('[me/profile] Unexpected error', err);
    return Response.json(
      { error: 'Profile request failed' },
      { status: 500 }
    );
  }
}