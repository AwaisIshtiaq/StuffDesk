'use client';

import { t } from '@/lib/i18n/en';
import {
  Avatar,
  AvatarFallback,
  AvatarImage,
} from '@/components/ui/avatar';
import { Card, CardContent } from '@/components/ui/card';

export interface OrgNode {
  name: string;
  employee_name: string;
  designation: string | null;
  department: string | null;
  reports_to: string | null;
  image: string | null;
  reports: OrgNode[];
  truncated: boolean;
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

export function OrgNodeView({
  node,
  depth,
}: {
  node: OrgNode;
  depth: number;
}) {
  return (
    <li className="relative">
      <Card>
        <CardContent className="flex items-start gap-3 p-3">
          <Avatar>
            {node.image ? (
              <AvatarImage src={node.image} alt={node.employee_name} />
            ) : null}
            <AvatarFallback>
              {initials(node.employee_name) || '?'}
            </AvatarFallback>
          </Avatar>
          <div className="min-w-0 flex-1">
            <p className="font-medium leading-tight">{node.employee_name}</p>
            {node.designation && (
              <p className="text-sm text-muted-foreground">
                {node.designation}
              </p>
            )}
            {node.department && (
              <p className="text-xs text-muted-foreground">
                {node.department}
              </p>
            )}
          </div>
        </CardContent>
      </Card>

      {node.truncated && (
        <p className="mt-1 text-xs italic text-muted-foreground">
          {t('orgChart.truncated')}
        </p>
      )}

      {node.reports.length > 0 && (
        <ul
          className="ml-6 mt-2 space-y-2 border-l border-muted pl-4"
          aria-label={`Reports of ${node.employee_name}`}
        >
          {node.reports.map((child) => (
            <OrgNodeView key={child.name} node={child} depth={depth + 1} />
          ))}
        </ul>
      )}

      {node.reports.length === 0 && !node.truncated && depth > 0 && (
        <p className="ml-6 mt-1 text-xs italic text-muted-foreground">
          {t('orgChart.empty')}
        </p>
      )}
    </li>
  );
}