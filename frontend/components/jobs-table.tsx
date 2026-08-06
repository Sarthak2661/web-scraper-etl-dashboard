"use client";

import { useMemo, useState } from "react";
import { ExternalLink, Search } from "lucide-react";
import { DataTableRegion, EmptyState } from "@/components/ui";
import { currency } from "@/lib/format";
import type { Job } from "@/lib/types";

export function JobsTable({ jobs }: { jobs: Job[] }) {
  const [query, setQuery] = useState("");
  const visibleJobs = useMemo(() => {
    const term = query.trim().toLowerCase();
    if (!term) return jobs;
    return jobs.filter((job) => [job.title, job.company, job.location, job.skills].some((value) => String(value ?? "").toLowerCase().includes(term)));
  }, [jobs, query]);

  return (
    <>
      <div className="jobs-toolbar">
        <label className="search-field"><Search size={15} /><span className="sr-only">Search jobs</span><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search title, company, location, or skill" /></label>
        <span>{visibleJobs.length} of {jobs.length} postings</span>
      </div>
      {visibleJobs.length ? (
        <DataTableRegion label="Filtered job postings">
          <table className="data-table jobs-table">
            <thead><tr><th>Role</th><th>Company</th><th>Location</th><th>Work mode</th><th>Salary range</th><th>Skills</th><th /></tr></thead>
            <tbody>{visibleJobs.map((job) => <tr key={`${job.source_name}-${job.external_id}`}>
              <td><strong>{job.title}</strong><small>{job.role_family}</small></td>
              <td>{job.company}</td>
              <td>{job.location || "Not listed"}</td>
              <td>{job.remote_type || "Not listed"}</td>
              <td>{salaryRange(job)}</td>
              <td className="truncate-cell">{job.skills || "No extracted skills"}</td>
              <td>{job.url && <a className="icon-link" href={job.url} target="_blank" rel="noreferrer" aria-label={`Open ${job.title} at ${job.company}`}><ExternalLink size={15} /></a>}</td>
            </tr>)}</tbody>
          </table>
        </DataTableRegion>
      ) : <EmptyState title="No jobs match this search" body="Clear the text search or broaden the location, salary, role, or source filters above." />}
    </>
  );
}

function salaryRange(job: Job): string {
  const code = job.salary_currency || "USD";
  if (job.salary_min != null && job.salary_max != null) return `${currency(job.salary_min, code)} - ${currency(job.salary_max, code)}`;
  if (job.salary_min != null) return `From ${currency(job.salary_min, code)}`;
  if (job.salary_max != null) return `Up to ${currency(job.salary_max, code)}`;
  return "Not listed";
}
