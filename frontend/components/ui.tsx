import { Info, SearchX } from "lucide-react";
import type { LucideIcon } from "lucide-react";

export function PageHeader({ eyebrow, title, description, action }: { eyebrow: string; title: string; description: string; action?: React.ReactNode }) {
  return (
    <div className="page-header">
      <div><span className="eyebrow">{eyebrow}</span><h1>{title}</h1><p>{description}</p></div>
      {action && <div className="page-action">{action}</div>}
    </div>
  );
}

export function MetricCard({ label, value, detail, help, icon: Icon, tone = "blue" }: { label: string; value: string; detail: string; help?: string; icon: LucideIcon; tone?: "blue" | "green" | "amber" | "cyan" }) {
  return (
    <div className={`metric-card tone-${tone}`}>
      <div className="metric-top">
        <span className="metric-label">{label}{help && <span className="info-tip" tabIndex={0} aria-label={`${label}: ${help}`}><Info size={13} /><span role="tooltip">{help}</span></span>}</span>
        <Icon size={17} aria-hidden="true" />
      </div>
      <strong>{value}</strong>
      <small>{detail}</small>
    </div>
  );
}

export function EmptyState({ title, body, action }: { title: string; body: string; action?: React.ReactNode }) {
  return <div className="empty-state"><SearchX size={22} aria-hidden="true" /><strong>{title}</strong><p>{body}</p>{action && <div className="empty-action">{action}</div>}</div>;
}

export function Panel({ title, description, children, action }: { title: string; description?: string; children: React.ReactNode; action?: React.ReactNode }) {
  return (
    <section className="panel">
      <div className="panel-head"><div><h2>{title}</h2>{description && <p>{description}</p>}</div>{action}</div>
      {children}
    </section>
  );
}

export function DataTableRegion({ label, children }: { label: string; children: React.ReactNode }) {
  return <div className="data-table-wrap" tabIndex={0} role="region" aria-label={`${label}. Scroll horizontally on smaller screens.`}>{children}</div>;
}
