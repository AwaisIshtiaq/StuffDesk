'use client';

import {
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { PortalNav } from '@/components/portal/nav';

const loginSchema = z.object({
  usr: z.string().min(1, 'Username is required'),
  pwd: z.string().min(1, 'Password is required'),
});
type LoginValues = z.infer<typeof loginSchema>;

interface SessionResponse {
  authenticated: boolean;
  user?: string;
  error?: string;
}

export default function PortalLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const queryClient = useQueryClient();

  const sessionQuery = useQuery<SessionResponse>({
    queryKey: ['session'],
    queryFn: async () => {
      const res = await fetch('/api/auth/session');
      return res.json();
    },
  });

  const loginForm = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { usr: '', pwd: '' },
  });

  const loginMutation = useMutation({
    mutationFn: async (values: LoginValues) => {
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(values),
      });
      if (!res.ok) {
        const body = (await res.json().catch(() => ({}))) as {
          error?: string;
        };
        throw new Error(body.error ?? 'Login failed');
      }
      return res.json();
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['session'] });
    },
  });

  if (sessionQuery.isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-muted-foreground">Loading…</p>
      </div>
    );
  }

  if (!sessionQuery.data?.authenticated) {
    return (
      <div className="flex min-h-screen items-center justify-center p-4">
        <form
          onSubmit={loginForm.handleSubmit((v) => loginMutation.mutate(v))}
          className="w-full max-w-sm space-y-4 rounded-lg border bg-card p-6 shadow-sm"
        >
          <h1 className="text-xl font-semibold">Sign in to StuffDesk</h1>

          <div>
            <label htmlFor="usr" className="block text-sm font-medium">
              Username
            </label>
            <input
              id="usr"
              autoComplete="username"
              className="mt-1 block w-full rounded border bg-background px-3 py-2"
              {...loginForm.register('usr')}
            />
            {loginForm.formState.errors.usr && (
              <p className="mt-1 text-sm text-red-600">
                {loginForm.formState.errors.usr.message}
              </p>
            )}
          </div>

          <div>
            <label htmlFor="pwd" className="block text-sm font-medium">
              Password
            </label>
            <input
              id="pwd"
              type="password"
              autoComplete="current-password"
              className="mt-1 block w-full rounded border bg-background px-3 py-2"
              {...loginForm.register('pwd')}
            />
            {loginForm.formState.errors.pwd && (
              <p className="mt-1 text-sm text-red-600">
                {loginForm.formState.errors.pwd.message}
              </p>
            )}
          </div>

          {loginMutation.error && (
            <p className="text-sm text-red-600">
              {loginMutation.error.message}
            </p>
          )}

          <button
            type="submit"
            disabled={loginMutation.isPending}
            className="w-full rounded bg-primary px-4 py-2 text-primary-foreground disabled:opacity-50"
          >
            {loginMutation.isPending ? 'Signing in…' : 'Sign in'}
          </button>
        </form>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col">
      <PortalNav />
      <main className="mx-auto w-full max-w-4xl flex-1 p-4 md:p-6">
        {children}
      </main>
    </div>
  );
}