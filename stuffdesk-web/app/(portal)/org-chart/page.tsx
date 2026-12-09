'use client';

import { useQuery } from '@tanstack/react-query';
import { OrgNodeView, type OrgNode } from '@/components/org-chart/org-node';
import { t } from '@/lib/i18n/en';
import {
  Alert,
  AlertDescription,
  AlertTitle,
} from '@/components/ui/alert';
import {
  Avatar,
  AvatarFallback,
  AvatarImage,
} from '@/components/ui/avatar';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';

async function fetchOrgChart(): Promise<OrgNode> {
  const res = await fetch('/api/me/org-chart');
  if (!res.ok) {
    const body = (await res.json().catch(() => ({}))) as {
      error?: string;
    };
    throw new Error(body.error ?? 'Could not load org chart');
  }
  return res.json();
}

function initials(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((s) => s[0])
    .join('')
    .toUpperCase();
}

export default function OrgChartPage() {
  const { data, isLoading, isError, error, refetch } = useQuery<OrgNode>({
    queryKey: ['me', 'org-chart'],
    queryFn: fetchOrgChart,
  });

  if (isLoading) {
    return <p className="text-muted-foreground">{t('orgChart.loading')}</p>;
  }

  if (isError) {
    return (
      <Alert variant="destructive">
        <AlertTitle>{t('orgChart.error')}</AlertTitle>
        <AlertDescription>
          {error instanceof Error ? error.message : 'Unknown error'}
        </AlertDescription>
        <Button
          variant="outline"
          size="sm"
          onClick={() => refetch()}
          className="mt-2"
        >
          Retry
        </Button>
      </Alert>
    );
  }

  if (!data) {
    return null;
  }

  const emptyChart = data.reports.length === 0 && !data.truncated;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">{t('orgChart.heading')}</h1>

      {emptyChart ? (
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <Avatar>
                {data.image ? (
                  <AvatarImage src={data.image} alt={data.employee_name} />
                ) : null}
                <AvatarFallback>
                  {initials(data.employee_name) || '?'}
                </AvatarFallback>
              </Avatar>
              <div>
                <p className="font-medium leading-tight">
                  {data.employee_name}
                </p>
                {data.designation && (
                  <p className="text-sm text-muted-foreground">
                    {data.designation}
                  </p>
                )}
                {data.department && (
                  <p className="text-xs text-muted-foreground">
                    {data.department}
                  </p>
                )}
              </div>
            </div>
            <p className="mt-3 text-sm text-muted-foreground">
              {t('orgChart.empty')}
            </p>
          </CardContent>
        </Card>
      ) : (
        <ul className="space-y-2">
          <OrgNodeView node={data} depth={0} />
        </ul>
      )}
    </div>
  );
}