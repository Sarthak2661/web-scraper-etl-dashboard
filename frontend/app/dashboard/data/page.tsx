import Link from "next/link";
import { Activity, ArrowRight, BookOpen, Database, ShieldCheck } from "lucide-react";
import { MetricCard, PageHeader, Panel } from "@/components/ui";
import { apiGetSafe } from "@/lib/api";
import type { QualityCheck, Run, Source } from "@/lib/types";

export default async function DataAndMethodologyPage() {
  const [checks, sources, runs] = await Promise.all([
    apiGetSafe<QualityCheck[]>("/quality", []),
    apiGetSafe<Source[]>("/sources?source_view=all", []),
    apiGetSafe<Run[]>("/runs?limit=100", []),
  ]);
  const passing = checks.filter((item) => item.status === "pass").length;
  const lowEvidenceRows = checks.find((item) => item.check_name === "skill_gap_support")?.failed_count ?? 0;

  return (
    <>
      <PageHeader eyebrow="Trust and provenance" title="Data & methodology" description="Inspect where the data came from, whether the latest run passed validation, and how SkillSync calculates its market signals." />
      <div className="metric-grid four">
        <MetricCard label="Active sources" value={String(sources.length)} detail="Present in the latest completed run" help="A source can be live, curated, fallback, or test-only." icon={Database} tone="blue" />
        <MetricCard label="Checks passed" value={`${passing}/${checks.length}`} detail="Latest validation report" help="High-severity failures can block warehouse loading." icon={ShieldCheck} tone="green" />
        <MetricCard label="Low-evidence skill rows" value={String(lowEvidenceRows)} detail="Fewer than 3 supporting records" help="These rows remain visible for exploration but should not be treated as strong market signals." icon={Activity} tone="amber" />
        <MetricCard label="Completed runs" value={String(runs.length)} detail="Available pipeline history" help="Comparable scheduled runs are required before interpreting trends." icon={BookOpen} tone="cyan" />
      </div>

      <Panel title="Inspect the evidence" description="Technical detail is grouped here so the main career workflow stays focused.">
        <div className="hub-list">
          <Link href="/dashboard/sources"><Database size={18} /><span><strong>Sources and confidence</strong><small>See active connectors, record counts, access requirements, and provenance labels.</small></span><ArrowRight size={17} /></Link>
          <Link href="/dashboard/quality"><ShieldCheck size={18} /><span><strong>Quality checks</strong><small>Review pass/fail results, severity, affected records, and validation messages.</small></span><ArrowRight size={17} /></Link>
          <Link href="/dashboard/pipeline"><Activity size={18} /><span><strong>Pipeline runs</strong><small>Inspect scheduler timing, connector status, duration, and failures.</small></span><ArrowRight size={17} /></Link>
          <Link href="/methodology"><BookOpen size={18} /><span><strong>Methodology</strong><small>Read score definitions, O*NET and BLS usage, confidence rules, and limitations.</small></span><ArrowRight size={17} /></Link>
        </div>
      </Panel>

      <div className="notice warning"><strong>Interpretation boundary:</strong> SkillSync demonstrates a reproducible intelligence pipeline. Its demo-scale snapshots are not representative estimates of the entire technology labor market.</div>
    </>
  );
}
