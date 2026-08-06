import Link from "next/link";
import { ArrowRight, BadgeCheck, BookOpenCheck, GitBranch, Sparkles } from "lucide-react";
import { EmptyState, MetricCard, PageHeader, Panel } from "@/components/ui";
import { apiGetResult } from "@/lib/api";
import { dashboardQuery, readJobFilters, readRoleFamily, readScope, scopeQuery, type DashboardSearchParams } from "@/lib/scope";
import type { Certification, SkillGap } from "@/lib/types";

export default async function CareerPathsPage({ searchParams }: { searchParams: DashboardSearchParams }) {
  const scope = await readScope(searchParams);
  const roleFamily = await readRoleFamily(searchParams);
  const jobFilters = await readJobFilters(searchParams);
  const query = scopeQuery(scope, roleFamily, jobFilters);
  const navigation = dashboardQuery(scope, roleFamily, jobFilters);
  const [skillResult, certificationResult] = await Promise.all([
    apiGetResult<SkillGap[]>(`/skill-gaps?limit=25&${query}`, []),
    apiGetResult<Certification[]>(`/certifications?limit=1000&${query}`, []),
  ]);
  const skills = skillResult.data;
  const certifications = certificationResult.data;
  const freeCertifications = certifications.filter((item) => item.free_or_paid === "Free").length;
  const topSkill = skills[0];

  return (
    <>
      <PageHeader eyebrow="From signal to action" title="Career paths" description="Start with a market signal, choose a learning route, then build evidence that you can apply the skill." />
      {(skillResult.error || certificationResult.error) && <div className="notice warning" role="status"><strong>Partial data:</strong> one or more career-path datasets could not be loaded. Available recommendations are shown below.</div>}
      <div className="metric-grid four">
        <MetricCard label="Priority skills" value={String(skills.length)} detail="Visible in this role and data scope" help="Skills are ranked using demand, growth, wage, learning supply, and saturation inputs." icon={Sparkles} tone="blue" />
        <MetricCard label="Top opportunity" value={topSkill?.skill ?? "Not available"} detail={topSkill ? `${topSkill.opportunity_index}/100 opportunity index` : "Try another data scope"} help="This is a prioritization signal, not a hiring forecast." icon={BookOpenCheck} tone="cyan" />
        <MetricCard label="Certifications" value={String(certifications.length)} detail="Relevant catalog matches" help="Recommendations combine skill relevance with the selected market scope." icon={BadgeCheck} tone="green" />
        <MetricCard label="Free credentials" value={String(freeCertifications)} detail="No exam fee listed" help="Always confirm current pricing with the provider before enrolling." icon={GitBranch} tone="amber" />
      </div>

      <Panel title="Choose your next step" description="Use this sequence to move from market evidence to visible proof of work.">
        <div className="journey-list">
          <Link href={`/dashboard/jobs?${navigation}`}><span>1</span><div><strong>Inspect matching jobs</strong><p>Review roles, employers, locations, salary ranges, and required skills.</p></div><ArrowRight size={17} /></Link>
          <Link href={`/dashboard/skills?${navigation}`}><span>2</span><div><strong>Identify a valuable skill</strong><p>Compare demand, learning supply, target roles, wages, and score inputs.</p></div><ArrowRight size={17} /></Link>
          <Link href={`/dashboard/certifications?${navigation}`}><span>3</span><div><strong>Choose a learning or certification path</strong><p>Compare provider, cost, level, provenance, and role relevance.</p></div><ArrowRight size={17} /></Link>
          <Link href={`/dashboard/practice?${navigation}`}><span>4</span><div><strong>Build evidence through practice</strong><p>Find current GitHub issues where the selected skill can be applied.</p></div><ArrowRight size={17} /></Link>
        </div>
      </Panel>

      <Panel title="Skills worth investigating" description="These are starting points for research, not automatic career recommendations.">
        {skills.length ? <div className="priority-list">{skills.slice(0, 6).map((skill) => <Link key={skill.skill} href={`/dashboard/skills/${encodeURIComponent(skill.skill)}?${navigation}`}><span><strong>{skill.skill}</strong><small>{skill.target_job_roles || "Multiple technology roles"}</small></span><b>{skill.opportunity_index}/100</b></Link>)}</div> : <EmptyState title="No career signals in this scope" body="Choose another role or data scope, or run the pipeline to create a completed snapshot." />}
      </Panel>
    </>
  );
}
