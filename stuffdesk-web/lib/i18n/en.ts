// All user-facing strings for the portal live here.
// Components call t('key') instead of hardcoding text, so adding
// Arabic (ar), Urdu (ur), or any other language later is one new
// file + one switch — never a string hunt across components.
// Translation-ready per Master Prompt §12.

export const en = {
  'nav.profile': 'Profile',
  'nav.orgChart': 'Org chart',
  'nav.logout': 'Logout',
  'nav.theme.light': 'Switch to light mode',
  'nav.theme.dark': 'Switch to dark mode',

  'profile.heading': 'My profile',
  'profile.loading': 'Loading profile…',
  'profile.error': 'Could not load your profile',
  'profile.field.name': 'Name',
  'profile.field.employeeId': 'Employee ID',
  'profile.field.company': 'Company',
  'profile.field.department': 'Department',
  'profile.field.designation': 'Designation',
  'profile.field.status': 'Status',
  'profile.field.joined': 'Date of joining',
  'profile.field.reportsTo': 'Reports to',

  'orgChart.heading': 'My org chart',
  'orgChart.loading': 'Loading org chart…',
  'orgChart.error': 'Could not load your org chart',
  'orgChart.empty': 'No direct reports.',
  'orgChart.truncated': 'More reports below (not shown)',
} as const;

export type TranslationKey = keyof typeof en;

export function t(key: TranslationKey): string {
  return en[key];
}