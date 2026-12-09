'use client';

import { useQuery } from '@tanstack/react-query';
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
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';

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

function ProfileField({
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
          <span className="italic text-muted-foreground">—</span>
        )}
      </dd>
    </div>
  );
}

function StatusField({ status }: { status: string }) {
  const variant =
    status.toLowerCase() === 'active'
      ? 'default'
      : status.toLowerCase() === 'inactive' ||
          status.toLowerCase() === 'suspended' ||
          status.toLowerCase() === 'left'
        ? 'destructive'
        : 'secondary';
  return (
    <div className="space-y-1">
      <dt className="text-sm font-medium text-muted-foreground">
        {t('profile.field.status')}
      </dt>
      <dd>
        <Badge variant={variant}>{status}</Badge>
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
      <Alert variant="destructive">
        <AlertTitle>{t('profile.error')}</AlertTitle>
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

  const initials = [data.first_name, data.last_name]
    .filter((s): s is string => Boolean(s))
    .map((s) => s[0])
    .join('')
    .toUpperCase();

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">{t('profile.heading')}</h1>

      <Card>
        <CardContent className="flex items-center gap-4 pt-6">
          <Avatar size="lg">
            {data.image ? (
              <AvatarImage src={data.image} alt={data.employee_name} />
            ) : null}
            <AvatarFallback>{initials || '?'}</AvatarFallback>
          </Avatar>
          <div className="flex-1">
            <p className="text-lg font-medium">{data.employee_name}</p>
            {data.designation && (
              <p className="text-sm text-muted-foreground">
                {data.designation}
              </p>
            )}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Details</CardTitle>
        </CardHeader>
        <CardContent>
          <dl className="grid gap-6 sm:grid-cols-2">
            <ProfileField
              label={t('profile.field.employeeId')}
              value={data.name}
            />
            <StatusField status={data.status} />
            <ProfileField
              label={t('profile.field.company')}
              value={data.company}
            />
            <ProfileField
              label={t('profile.field.department')}
              value={data.department}
            />
            <ProfileField
              label={t('profile.field.designation')}
              value={data.designation}
            />
            <ProfileField
              label={t('profile.field.joined')}
              value={data.date_of_joining}
            />
            <ProfileField
              label={t('profile.field.reportsTo')}
              value={data.reports_to}
            />
          </dl>
        </CardContent>
      </Card>
    </div>
  );
}