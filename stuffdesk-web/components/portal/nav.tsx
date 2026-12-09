'use client';

import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useState } from 'react';
import { ThemeToggle } from './theme-toggle';
import { Button } from '@/components/ui/button';
import { Separator } from '@/components/ui/separator';
import { t } from '@/lib/i18n/en';

const LINKS = [
  { href: '/profile', key: 'nav.profile' as const },
  { href: '/org-chart', key: 'nav.orgChart' as const },
];

export function PortalNav() {
  const pathname = usePathname();
  const router = useRouter();
  const [loggingOut, setLoggingOut] = useState(false);

  async function handleLogout() {
    setLoggingOut(true);
    try {
      await fetch('/api/auth/logout', { method: 'POST' });
      router.push('/');
      router.refresh();
    } finally {
      setLoggingOut(false);
    }
  }

  return (
    <header className="border-b bg-background">
      <div className="mx-auto flex max-w-4xl items-center justify-between gap-4 px-4 py-3">
        <div className="flex items-center gap-4">
          <Link href="/profile" className="font-semibold">
            StuffDesk
          </Link>
          <Separator orientation="vertical" className="h-6" />
          <nav className="flex gap-1">
            {LINKS.map((link) => (
              <Button
                key={link.href}
                render={<Link href={link.href} />}
                variant={pathname === link.href ? 'secondary' : 'ghost'}
                size="sm"
              >
                {t(link.key)}
              </Button>
            ))}
          </nav>
        </div>
        <div className="flex items-center gap-2">
          <ThemeToggle />
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={handleLogout}
            disabled={loggingOut}
          >
            {loggingOut ? '…' : t('nav.logout')}
          </Button>
        </div>
      </div>
    </header>
  );
}