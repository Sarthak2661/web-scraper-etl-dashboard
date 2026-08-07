import { Banknote, BriefcaseBusiness, Building2, MapPin } from "lucide-react";
import { JobsTable } from "@/components/jobs-table";
import { EmptyState, MetricCard, PageHeader, Panel } from "@/components/ui";
import { apiGetResult } from "@/lib/api";
import { readJobFilters, readRoleFamily, readScope, scopeQuery, type DashboardSearchParams } from "@/lib/scope";
import type { Job, JobFacets } from "@/lib/types";

export default async function JobsPage({ searchParams }: { searchParams: DashboardSearchParams }) {
  const scope = await readScope(searchParams);
  const roleFamily = await readRoleFamily(searchParams);
  const jobFilters = await readJobFilters(searchParams);
  const query = scopeQuery(scope, roleFamily, jobFilters);
  const [result, facetsResult] = await Promise.all([
    apiGetResult<Job[]>(`/jobs?limit=1000&${query}`, []),
    apiGetResult<JobFacets>(`/job-facets?${query}`, { countries: [], locations: [], salary_records: 0, salary_currency: "MIXED", salary_note: "Salary data is unavailable." }),
  ]);
  const jobs = result.data;
  const selectedMarket = jobFilters.country ? facetsResult.data.countries.find((market) => market.country_code === jobFilters.country) : undefined;
  const salaryRecords = jobs.filter((job) => job.salary_min != null || job.salary_max != null).length;
  const locations = new Set(jobs.map((job) => job.city || job.location).filter(Boolean));
  const countries = new Set(jobs.map((job) => job.country).filter(Boolean));
  const companies = new Set(jobs.map((job) => job.company).filter(Boolean));

  return (
    <>
      <PageHeader eyebrow="Job evidence" title="Matching job postings" description="Filter the retained market snapshot by role, location, and reported annual salary, then inspect the postings behind each skill signal." />
      {result.error && <div className="notice danger" role="alert"><strong>Jobs could not be loaded.</strong> Confirm that FastAPI is running, then refresh this page.</div>}
      <div className="metric-grid four">
        <MetricCard label="Matching jobs" value={String(jobs.length)} detail="Postings in the current filter" help="Records retained after source, role, location, and salary filters are applied." icon={BriefcaseBusiness} tone="blue" />
        <MetricCard label="Markets" value={String(countries.size)} detail={`${locations.size} cities represented`} help="Country and city are normalized from source location data. Remote-only records can remain unassigned." icon={MapPin} tone="cyan" />
        <MetricCard label="Employers" value={String(companies.size)} detail="Distinct companies" help="Company names are taken from the source record and lightly cleaned during ETL." icon={Building2} tone="green" />
        <MetricCard label="Salary coverage" value={String(salaryRecords)} detail={`${jobs.length ? Math.round((salaryRecords / jobs.length) * 100) : 0}% of matching jobs`} help="Salary filters only retain postings with a reported annual range in the selected market currency." icon={Banknote} tone="amber" />
      </div>
      <div className="notice neutral"><strong>Salary note:</strong> values are annual figures in each posting&apos;s local currency. Select one country before applying a salary band; SkillSync does not convert currencies or compare purchasing power.</div>
      {selectedMarket && <div className={`notice ${selectedMarket.sample_confidence === "demo_only" || selectedMarket.sample_confidence === "limited" ? "warning" : "neutral"}`}><strong>{selectedMarket.country}: {selectedMarket.job_count} retained postings.</strong> {selectedMarket.sample_note}</div>}
      <Panel title="Job results" description="Use the global controls above to change market scope, role family, location, or salary band.">
        {jobs.length ? <JobsTable jobs={jobs} /> : <EmptyState title="No jobs match these filters" body={result.error ? "The data service did not return a usable response." : "Try clearing the salary band, choosing all locations, or widening the source and role filters."} />}
      </Panel>
    </>
  );
}
