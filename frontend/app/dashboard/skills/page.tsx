import { EmptyState, PageHeader, Panel } from "@/components/ui";
import { SkillsTable } from "@/components/skills-table";
import { apiGetResult } from "@/lib/api";
import { readJobFilters, readRoleFamily, readScope, scopeQuery, type DashboardSearchParams } from "@/lib/scope";
import type { SkillGap } from "@/lib/types";

export default async function SkillsPage({ searchParams }: { searchParams: DashboardSearchParams }) {
  const scope = await readScope(searchParams);
  const roleFamily = await readRoleFamily(searchParams);
  const jobFilters = await readJobFilters(searchParams);
  const result = await apiGetResult<SkillGap[]>(`/skill-gaps?limit=1000&${scopeQuery(scope, roleFamily, jobFilters)}`, []);
  const skills = result.data;
  return <><PageHeader eyebrow="Skill intelligence" title="Skill explorer" description="Search the market taxonomy, compare demand with learning supply, and inspect the evidence behind each opportunity score." />{result.error && <div className="notice danger" role="alert"><strong>Skills could not be loaded.</strong> Confirm that FastAPI is running, then refresh this page.</div>}<Panel title="Market skill index" description="Scores use the latest pipeline output and can change after scheduled runs.">{skills.length ? <SkillsTable skills={skills} scope={scope} roleFamily={roleFamily} jobFilters={jobFilters} /> : <EmptyState title="No skills in this data scope" body={result.error ? "The data service did not return a usable response." : "The latest run did not include matching job or course records. Choose another scope or run the pipeline with live sources enabled."} />}</Panel></>;
}
