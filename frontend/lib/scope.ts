const allowedScopes = new Set(["all", "curated", "live", "demo"]);

export const roleFamilies = [
  "Data & Analytics",
  "Software Engineering",
  "AI & Machine Learning",
  "Cloud & Platform",
  "Database",
  "IT & Security",
  "Technology Consulting",
  "Other Technology",
] as const;

const allowedRoleFamilies = new Set<string>(roleFamilies);
export type DashboardSearchParams = Promise<{
  scope?: string | string[];
  role?: string | string[];
  location?: string | string[];
  country?: string | string[];
  city?: string | string[];
  salary_min?: string | string[];
  salary_max?: string | string[];
}>;

export type JobFilters = {
  location: string;
  country?: string;
  city?: string;
  salaryMin?: number;
  salaryMax?: number;
};

export async function readScope(searchParams?: DashboardSearchParams): Promise<string> {
  const params = searchParams ? await searchParams : {};
  const raw = Array.isArray(params.scope) ? params.scope[0] : params.scope;
  return raw && allowedScopes.has(raw) ? raw : "all";
}

export async function readRoleFamily(searchParams?: DashboardSearchParams): Promise<string> {
  const params = searchParams ? await searchParams : {};
  const raw = Array.isArray(params.role) ? params.role[0] : params.role;
  return raw && allowedRoleFamilies.has(raw) ? raw : "";
}

export async function readJobFilters(searchParams?: DashboardSearchParams): Promise<JobFilters> {
  const params = searchParams ? await searchParams : {};
  const locationValue = Array.isArray(params.location) ? params.location[0] : params.location;
  const countryValue = Array.isArray(params.country) ? params.country[0] : params.country;
  const cityValue = Array.isArray(params.city) ? params.city[0] : params.city;
  const minimumValue = Array.isArray(params.salary_min) ? params.salary_min[0] : params.salary_min;
  const maximumValue = Array.isArray(params.salary_max) ? params.salary_max[0] : params.salary_max;
  const salaryMin = parseSalary(minimumValue);
  const salaryMax = parseSalary(maximumValue);
  return {
    location: locationValue?.trim().slice(0, 120) ?? "",
    country: /^[A-Z]{2}$/.test(countryValue ?? "") ? countryValue : undefined,
    city: cityValue?.trim().slice(0, 80) || undefined,
    salaryMin,
    salaryMax: salaryMin != null && salaryMax != null && salaryMax < salaryMin ? undefined : salaryMax,
  };
}

export function scopeQuery(scope: string, roleFamily = "", filters: JobFilters = { location: "" }): string {
  const params = new URLSearchParams({ source_view: scope });
  if (roleFamily) params.set("role_family", roleFamily);
  if (filters.location) params.set("location", filters.location);
  if (filters.country) params.set("country", filters.country);
  if (filters.city) params.set("city", filters.city);
  if (filters.salaryMin != null) params.set("salary_min", String(filters.salaryMin));
  if (filters.salaryMax != null) params.set("salary_max", String(filters.salaryMax));
  return params.toString();
}

export function dashboardQuery(scope: string, roleFamily = "", filters: JobFilters = { location: "" }): string {
  const params = new URLSearchParams({ scope });
  if (roleFamily) params.set("role", roleFamily);
  if (filters.location) params.set("location", filters.location);
  if (filters.country) params.set("country", filters.country);
  if (filters.city) params.set("city", filters.city);
  if (filters.salaryMin != null) params.set("salary_min", String(filters.salaryMin));
  if (filters.salaryMax != null) params.set("salary_max", String(filters.salaryMax));
  return params.toString();
}

function parseSalary(value?: string): number | undefined {
  if (!value) return undefined;
  const parsed = Number(value);
  return Number.isInteger(parsed) && parsed >= 0 && parsed <= 20000000 ? parsed : undefined;
}
