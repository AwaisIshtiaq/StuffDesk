import 'server-only';
import { cookies } from 'next/headers';
import { z } from 'zod';
import { FrappeError, getFrappeClient } from '@/lib/frappe/client';
import { myOrgChartResponseSchema } from '@/lib/frappe/schemas';
import { SESSION_COOKIE_NAME, verifySessionCookie } from '@/lib/frappe/auth';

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
    cookieStore.delete(SESSION_COOKIE_NAME);
    return Response.json(
      { error: 'Not authenticated' },
      { status: 401 }
    );
  }

  try {
    const result = await getFrappeClient().request(
      '/api/method/stuffdesk.stuffdesk.api.me.get_my_org_chart',
      { cookie: `sid=${sid}` }
    );

    const parsed = myOrgChartResponseSchema.parse(result.data);

    return Response.json(parsed.message);
  } catch (err) {
    if (err instanceof FrappeError) {
      if (UNAUTHENTICATED_STATUSES.has(err.status)) {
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
      console.error('[me/org-chart] FrappeError', {
        status: err.status,
        endpoint: err.endpoint,
      });
      return Response.json(
        { error: 'Org chart service unavailable' },
        { status: 502 }
      );
    }

    if (err instanceof z.ZodError) {
      // Recursive schemas are the most likely place for a Frappe
      // shape change to slip through. Log the full issues array so
      // we can see exactly which node/field failed.
      console.error(
        '[me/org-chart] Frappe response did not match schema',
        err.issues
      );
      return Response.json(
        { error: 'Unexpected response from server' },
        { status: 502 }
      );
    }

    console.error('[me/org-chart] Unexpected error', err);
    return Response.json(
      { error: 'Org chart request failed' },
      { status: 500 }
    );
  }
}