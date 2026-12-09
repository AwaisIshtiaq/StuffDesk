import { z } from 'zod';

// Zod schemas for Frappe API responses.
// Every schema MUST match a response body that was captured with curl
// against the live Frappe v16 instance on stuffdesk.localhost.
// Unverified endpoints have no schema here — they will be added only
// after their real response is captured (Rule 4: no guessing Frappe).

// Verified 2026-12-04 against GET /api/method/ping
export const frappePingResponseSchema = z.object({
  message: z.literal('pong'),
});

// Verified 2026-12-04 against POST /api/method/login
export const frappeLoginResponseSchema = z.object({
  message: z.string(),
  home_page: z.string(),
  full_name: z.string(),
});

// Verified 2026-12-04 against GET /api/method/frappe.auth.get_logged_user
// WITH a valid sid cookie.
export const frappeSessionResponseSchema = z.object({
  message: z.string(),
});

// Verified 2026-12-09 against
// GET /api/method/stuffdesk.stuffdesk.api.me.get_my_profile
// Fields match PROFILE_FIELDS in the repository exactly.
// Nullable fields: last_name, department, designation, reports_to,
// user_id, date_of_joining, image — HR may leave them unset.
export const employeeProfileSchema = z.object({
  name: z.string(),
  employee_name: z.string(),
  first_name: z.string(),
  last_name: z.string().nullable(),
  company: z.string(),
  department: z.string().nullable(),
  designation: z.string().nullable(),
  reports_to: z.string().nullable(),
  user_id: z.string().nullable(),
  status: z.string(),
  date_of_joining: z.string().nullable(),
  image: z.string().nullable(),
});

// Verified 2026-12-09 against
// GET /api/method/stuffdesk.stuffdesk.api.me.get_my_org_chart
// Same fields as the profile, plus a recursive reports array and a
// truncated flag. The recursive shape uses z.lazy so the schema can
// reference itself — org trees have no fixed depth.
export type OrgChartNode = {
  name: string;
  employee_name: string;
  designation: string | null;
  department: string | null;
  reports_to: string | null;
  image: string | null;
  reports: OrgChartNode[];
  truncated: boolean;
};

export const orgChartNodeSchema: z.ZodType<OrgChartNode> = z.lazy(() =>
  z.object({
    name: z.string(),
    employee_name: z.string(),
    designation: z.string().nullable(),
    department: z.string().nullable(),
    reports_to: z.string().nullable(),
    image: z.string().nullable(),
    reports: z.array(orgChartNodeSchema),
    truncated: z.boolean(),
  })
);

// Frappe wraps every whitelisted return value in {message: ...}.
// These wrapper schemas are what the BFF actually validates against.
export const myProfileResponseSchema = z.object({
  message: employeeProfileSchema,
});

// Root node carries the full profile fields PLUS reports/truncated,
// so the schema merges both. Children carry only the org node fields.
export const myOrgChartResponseSchema = z.object({
  message: z.intersection(employeeProfileSchema, orgChartNodeSchema),
});

export type FrappePingResponse = z.infer<typeof frappePingResponseSchema>;
export type FrappeLoginResponse = z.infer<typeof frappeLoginResponseSchema>;
export type FrappeSessionResponse = z.infer<typeof frappeSessionResponseSchema>;
export type EmployeeProfile = z.infer<typeof employeeProfileSchema>;
export type MyProfileResponse = z.infer<typeof myProfileResponseSchema>;
export type MyOrgChartResponse = z.infer<typeof myOrgChartResponseSchema>;