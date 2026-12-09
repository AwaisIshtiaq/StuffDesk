'use client';

import { useQuery } from '@tanstack/react-query';
import { t } from '@/lib/i18n/en';

interface Profile {
  name: string;
  employee_name: string;
  first_name: string;
  last_name: string | null;
  company: string;
  department: string | null;
  designation: string | null;
  reports_to: string | null;
  user_id: string | null;
  status: string;
  date_of_joining: string | null;
  image: string | null;
}

async function fetchProfile(): Promise<Profile> {
  const res = await fetch('/api/me/profile');
  if (!res.ok) {
    const body = (await res.json().catch(() => ({}))) as {
      error?: string;
    };
    throw new Error(body.error ?? 'Could not load profile');
  }
  return res.json();
}

function Field({
  label,
  value,
}: {
  label: string;
  value: string | null | undefined;
}) {
  return (
    <div className="space-y-1">
      <dt className="text-sm font-medium text-muted-foreground">{label}</dt>
      <dd className="text-base">
        {value && value.length > 0 ? (
          value
        ) : (
          <span className="text-muted-foreground italic">—</span>
        )}
      </dd>
    </div>
  );
}

export default function ProfilePage() {
  const { data, isLoading, isError, error, refetch } = useQuery<Profile>({
    queryKey: ['me', 'profile'],
    queryFn: fetchProfile,
  });

  if (isLoading) {
    return <p className="text-muted-foreground">{t('profile.loading')}</p>;
  }

  if (isError) {
    return (
      <div className="space-y-2 rounded-lg border border-red-200 bg-red-50 p-4 dark:border-red-900 dark:bg-red-950">
        <p className="font-medium text-red-800 dark:text-red-200">
          {t('profile.error')}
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

  const initials = [data.first_name, data.last_name]
    .filter((s): s is string => Boolean(s))
    .map((s) => s[0])
    .join('')
    .toUpperCase();

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">{t('profile.heading')}</h1>

      <section className="flex items-center gap-4 rounded-lg border bg-card p-4">
        {data.image ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={data.image}
            alt={data.employee_name}
            className="h-16 w-16 rounded-full object-cover"
          />
        ) : (
          <div className="flex h-16 w-16 items-center justify-center rounded-full bg-muted text-lg font-medium">
            {initials || '?'}
          </div>
        )}
        <div>
          <p className="text-lg font-medium">{data.employee_name}</p>
          {data.designation && (
            <p className="text-sm text-muted-foreground">
              {data.designation}
            </p>
          )}
        </div>
      </section>

      <dl className="grid gap-6 sm:grid-cols-2">
        <Field label={t('profile.field.employeeId')} value={data.name} />
        <Field label={t('profile.field.status')} value={data.status} />
        <Field label={t('profile.field.company')} value={data.company} />
        <Field
          label={t('profile.field.department')}
          value={data.department}
        />
        <Field
          label={t('profile.field.designation')}
          value={data.designation}
        />
        <Field
          label={t('profile.field.joined')}
          value={data.date_of_joining}
        />
        <Field
          label={t('profile.field.reportsTo')}
          value={data.reports_to}
        />
      </dl>
    </div>
  );
}