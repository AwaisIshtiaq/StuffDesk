import 'server-only';
import { cookies } from 'next/headers';
import { FrappeError, getFrappeClient } from '@/lib/frappe/client';
import { SESSION_COOKIE_NAME, verifySessionCookie } from '@/lib/frappe/auth';


export async function POST(): Promise<Response> {
  const cookieStore = await cookies();
  const raw = cookieStore.get(SESSION_COOKIE_NAME)?.value;

  // Always clear our cookie, even if Frappe logout fails below.
  // A local logout must be reliable from the user's point of view.
  cookieStore.delete(SESSION_COOKIE_NAME);

  if (!raw) {
    return Response.json({ authenticated: false });
  }

  const sid = verifySessionCookie(raw);
  if (!sid) {
    // Cookie was tampered with or secret rotated. Nothing to revoke
    // server-side because we cannot prove the sid is real.
    return Response.json({ authenticated: false });
  }

  try {
    await getFrappeClient().request('/api/method/logout', {
      method: 'POST',
      cookie: `sid=${sid}`,
    });
    return Response.json({ authenticated: false });
  } catch (err) {
    if (err instanceof FrappeError) {
      // Frappe logout failed (e.g. sid already expired). Our cookie
      // is already cleared above, so the browser is still logged
      // out from this portal's perspective. Log for ops, return 200.
      console.error('[auth/logout] Frappe logout failed', {
        status: err.status,
        endpoint: err.endpoint,
      });
      return Response.json({ authenticated: false });
    }
    console.error('[auth/logout] Unexpected error', err);
    return Response.json({ authenticated: false });
  }
}