import { AppShell } from "@/components/app-shell";
import { apiGetSafe } from "@/lib/api";
import type { JobFacets } from "@/lib/types";

export const dynamic = "force-dynamic";

export default async function DashboardLayout({ children }: { children: React.ReactNode }) {
  const [health, jobFacets] = await Promise.all([
    apiGetSafe<{ status: string; latest_run_id?: string }>("/health", { status: "offline" }),
    apiGetSafe<JobFacets>("/job-facets?source_view=all", { countries: [], locations: [], salary_records: 0, salary_currency: "MIXED", salary_note: "Salary data is unavailable." }),
  ]);
  return <AppShell apiReady={health.status === "ok"} runId={health.latest_run_id} jobFacets={jobFacets}>{children}</AppShell>;
}
