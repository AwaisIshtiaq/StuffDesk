'use client';

import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useState, type ReactNode } from 'react';

// One QueryClient per browser session. useState with a function
// initializer is the standard Next.js App Router pattern — it
// guarantees exactly one client even under React strict mode and
// HMR, and it works because 'use client' keeps this off the server.
export function Providers({ children }: { children: ReactNode }) {
  const [client] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            // Portal data changes rarely (profile, org chart) but
            // refetching on every window focus is annoying in an
            // HRM context. 30s stale time covers quick navigation.
            staleTime: 30_000,
            retry: 1,
            refetchOnWindowFocus: false,
          },
        },
      })
  );

  return (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  );
}