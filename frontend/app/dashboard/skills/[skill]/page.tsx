import Link from "next/link";
import { ArrowLeft, BookOpenCheck, BriefcaseBusiness, ExternalLink, Gauge, TrendingUp, WalletCards } from "lucide-react";
import { DataTableRegion, EmptyState, MetricCard, PageHeader, Panel } from "@/components/ui";
import { apiGetSafe } from "@/lib/api";
import { currency, labelClass } from "@/lib/format";
import { dashboardQuery, readJobFilters, readRoleFamily, readScope, scopeQuery, type DashboardSearchParams } from "@/lib/scope";
import type { SkillProfile } from "@/lib/types";

export default async function SkillDetailPage({ params, searchParams }: { params: Promise<{ skill: string }>; searchParams: DashboardSearchParams }) {
  const { skill: encodedSkill } = await params;
  const scope = await readScope(searchParams);
  const roleFamily = await readRoleFamily(searchParams);
  const jobFilters = await readJobFilters(searchParams);
  const skill = decodeURIComponent(encodedSkill);
  const navigation = dashboardQuery(scope, roleFamily, jobFilters);
  const profile = await apiGetSafe<SkillProfile | null>(`/skills/${encodeURIComponent(skill)}?${scopeQuery(scope, roleFamily, jobFilters)}`, null);
  if (!profile?.gap) return <><Link className="back-link" href={`/dashboard/skills?${navigation}`}><ArrowLeft size={15} /> Back to skills</Link><div className="empty-state"><strong>Skill data unavailable</strong><p>The API did not return a profile for {skill} in this data scope.</p></div></>;
  const gap = profile.gap;
  const references = String(gap.onet_reference_url ?? "").split(" | ").filter(Boolean);
  const scoreComponents = [
    { label: "Demand", score: gap.demand_score, contribution: 0.35 * gap.demand_score },
    { label: "Growth", score: gap.growth_score, contribution: 0.25 * gap.growth_score },
    { label: "Salary premium", score: gap.salary_premium_score, contribution: 0.25 * gap.salary_premium_score },
    { label: "Learning supply", score: gap.course_supply_score, contribution: -0.20 * gap.course_supply_score },
    { label: "Saturation", score: gap.saturation_score, contribution: -0.15 * gap.saturation_score },
  ];
  return (
    <>
      <Link className="back-link" href={`/dashboard/skills?${navigation}`}><ArrowLeft size={15} /> Back to skill explorer</Link>
      <PageHeader eyebrow={gap.category} title={profile.skill} description={`Target roles: ${gap.target_job_roles}`} action={<span className={labelClass(gap.opportunity_label)}>{gap.opportunity_label}</span>} />
      <div className="metric-grid four">
        <MetricCard label="Opportunity index" value={`${gap.opportunity_index}/100`} detail="Composite prioritization score" help="Combines demand, growth, wage premium, learning supply, and saturation. It is not a hiring forecast." icon={Gauge} tone="blue" />
        <MetricCard label="Job demand" value={String(profile.job_count)} detail={`Normalized score ${gap.demand_score}/100`} help="Number of matching postings plus a normalized demand score within the selected dataset." icon={BriefcaseBusiness} tone="cyan" />
        <MetricCard label="Learning supply" value={String(profile.course_count)} detail={`Normalized score ${gap.course_supply_score}/100`} help="Matching courses and learning resources. Higher supply reduces the opportunity score." icon={BookOpenCheck} tone="green" />
        <MetricCard label="Median wage evidence" value={currency(gap.onet_wage_median_annual)} detail={`${gap.bls_growth_percent ?? 0}% projected growth`} help="Occupation-level evidence from mapped O*NET and BLS references, not a guaranteed salary for this skill." icon={WalletCards} tone="amber" />
      </div>

      <Panel title="Why this skill ranks here" description="The score combines market upside with supply and saturation penalties.">
        <div className="score-equation"><span className="score-base"><small>Starting point</small><strong>50.0</strong></span>{scoreComponents.map((item) => <span className={item.contribution >= 0 ? "positive" : "negative"} key={item.label}><small>{item.label}</small><strong>{item.contribution >= 0 ? "+" : ""}{item.contribution.toFixed(1)}</strong><em>Input {item.score}/100</em></span>)}<span className="score-total"><small>Final index</small><strong>{gap.opportunity_index}</strong></span></div>
        <div className="score-grid" aria-label="Raw opportunity score inputs">
          {scoreComponents.map((item) => <div key={item.label}><span>{item.label}</span><strong>{item.score}/100</strong><i><em style={{ width: `${item.score}%` }} /></i></div>)}
        </div>
        <p className="chart-note">The weighted components are added to a 50-point baseline and constrained to a 0-100 range.</p>
        <div className="evidence-note"><TrendingUp size={17} /><div><strong>{gap.market_direction} market direction</strong><p>{gap.onet_growth_outlook || "Growth evidence is not available for this mapping."} / O*NET-SOC {gap.onet_soc_codes || "not mapped"}</p></div></div>
        {references.length > 0 && <div className="reference-links">{references.map((url, index) => <a key={url} href={url} target="_blank" rel="noreferrer">Evidence source {index + 1} <ExternalLink size={13} /></a>)}</div>}
      </Panel>

      <Panel title="Matching jobs" description="A sample of postings where the pipeline extracted this skill.">{profile.sample_jobs.length ? <DataTableRegion label={`Jobs mentioning ${profile.skill}`}><table className="data-table"><thead><tr><th>Role</th><th>Company</th><th>Location</th><th>Work mode</th><th>Salary range</th><th /></tr></thead><tbody>{profile.sample_jobs.map((job) => <tr key={job.external_id}><td><strong>{job.title}</strong></td><td>{job.company}</td><td>{job.location}</td><td>{job.remote_type}</td><td>{job.salary_min ? `${currency(job.salary_min, job.salary_currency || "USD")} - ${currency(job.salary_max, job.salary_currency || "USD")}` : "Not listed"}</td><td>{job.url && <a className="icon-link" href={job.url} target="_blank" rel="noreferrer" aria-label={`Open ${job.title}`}><ExternalLink size={15} /></a>}</td></tr>)}</tbody></table></DataTableRegion> : <EmptyState title="No matching jobs in this scope" body="The skill can still have learning or occupation evidence even when no retained posting matches the current filters." />}</Panel>

      <Panel title="Learning resources" description="Courses and documentation that cover this skill.">{profile.sample_courses.length ? <div className="resource-list">{profile.sample_courses.map((course) => <article key={course.external_id}><div><span className="badge neutral">{course.level || "Any level"}</span><h3>{course.title}</h3><p>{course.platform} / {course.source_confidence.replaceAll("_", " ")}</p></div><a className="icon-link" href={course.url} target="_blank" rel="noreferrer" aria-label={`Open ${course.title}`}><ExternalLink size={16} /></a></article>)}</div> : <EmptyState title="No learning resources in this scope" body="Try the curated or all-source view to include repeatable learning catalogs." />}</Panel>
    </>
  );
}
