export function percent(value: number | null | undefined): string { return value == null || Number.isNaN(value) ? "—" : `${Math.round(value)}%`; }
export function dateLabel(value: string | null | undefined): string { return value ? new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(new Date(value)) : "Not set"; }
export function titleCase(value: string): string { return value.replace(/[_-]/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase()); }
