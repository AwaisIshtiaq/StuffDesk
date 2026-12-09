'use client';

import { useQuery } from '@tanstack/react-query';
import { OrgNodeView, type OrgNode } from '@/components/org-chart/org-node';
import { t } from '@/lib/i18n/en';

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
      <div className="space-y-2 rounded-lg border border-red-200 bg-red-50 p-4 dark:border-red-900 dark:bg-red-950">
        <p className="font-medium text-red-800 dark:text-red-200">
          {t('orgChart.error')}
        </p>
        <p className="text-sm text-red-700 dark:text-red-300">
          {error instanceof Error ? error.message : 'Unknown error'}
        </p>
        <button
          type="button"
          onClick={() => refetch()}
          className="rounded border border-red-300 px-3 py-1 text-sm hover:bg-red-100 dark:border-red-800 dark:hover:bg-red-900"
        >
          Retry
        </button>
      </div>
    );
  }

  if (!data) {
    return null;
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">{t('orgChart.heading')}</h1>

      {data.reports.length === 0 && !data.truncated ? (
        <div className="rounded-lg border bg-card p-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-muted text-xs font-medium">
              {data.employee_name
                .split(/\s+/)
                .slice(0, 2)
                .map((s) => s[0])
                .join('')
                .toUpperCase() || '?'}
            </div>
            <div>
              <p className="font-medium leading-tight">{data.employee_name}</p>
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
        </div>
      ) : (
        <ul className="space-y-2">
          <OrgNodeView node={data} depth={0} />
        </ul>
      )}
    </div>
  );
}