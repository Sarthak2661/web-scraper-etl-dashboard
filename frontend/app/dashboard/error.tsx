"use client";

import Link from "next/link";
import { AlertTriangle, RefreshCw } from "lucide-react";

export default function DashboardError({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <div className="error-state" role="alert">
      <span><AlertTriangle size={22} /></span>
      <h1>This view could not be loaded</h1>
      <p>The pipeline data may be unavailable or the API may still be starting. Try the request again, then inspect Data & Methodology if the problem continues.</p>
      <div><button type="button" className="button primary" onClick={reset}><RefreshCw size={15} /> Try again</button><Link className="button secondary" href="/dashboard/data">Check data status</Link></div>
    </div>
  );
}
