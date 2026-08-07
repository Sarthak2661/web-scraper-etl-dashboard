"use client";

import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  BookOpen,
  BriefcaseBusiness,
  CircleDollarSign,
  ChevronLeft,
  Compass,
  LayoutDashboard,
  MapPin,
  Menu,
  Newspaper,
  RotateCcw,
  Search,
  Sparkles,
  X,
} from "lucide-react";
import { roleFamilies } from "@/lib/scope";
import type { JobFacets } from "@/lib/types";

const navItems = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/dashboard/jobs", label: "Browse jobs", icon: BriefcaseBusiness },
  { href: "/dashboard/skills", label: "Explore skills", icon: Search },
  { href: "/dashboard/career", label: "Career paths", icon: Compass },
  { href: "/dashboard/reports", label: "Weekly briefing", icon: Newspaper },
  { href: "/dashboard/data", label: "Data & methodology", icon: BookOpen },
];

const scopeLabels: Record<string, string> = {
  demo: "Reliable demo",
  live: "Verified live",
  curated: "Curated snapshot",
  all: "All collected sources",
};

const sampleConfidenceLabels: Record<string, string> = {
  demo_only: "demo only",
  limited: "limited sample",
  directional: "directional",
  broader: "broader sample",
};

const salaryBands: Record<string, number[]> = {
  IN: [500000, 1000000, 1500000, 2000000, 3000000, 4000000, 5000000, 7500000],
  US: [50000, 75000, 100000, 125000, 150000, 175000, 200000, 250000],
  GB: [30000, 45000, 60000, 75000, 90000, 110000, 130000, 160000],
  IE: [35000, 50000, 65000, 80000, 95000, 115000, 140000, 170000],
  DE: [35000, 50000, 65000, 80000, 95000, 115000, 140000, 170000],
  AE: [60000, 100000, 150000, 200000, 250000, 350000, 450000, 600000],
};

function formatSalary(amount: number, currency = "USD"): string {
  return new Intl.NumberFormat("en", { style: "currency", currency, maximumFractionDigits: 0, notation: "compact" }).format(amount);
}

function NavLink({ href, label, icon: Icon, onClick }: (typeof navItems)[number] & { onClick?: () => void }) {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const query = new URLSearchParams(searchParams.toString());
  if (!query.has("scope")) query.set("scope", "all");
  const active = href === "/dashboard" ? pathname === href : pathname.startsWith(href);
  return (
    <Link className={`nav-link ${active ? "active" : ""}`} href={`${href}?${query.toString()}`} onClick={onClick}>
      <Icon size={17} strokeWidth={1.8} />
      <span>{label}</span>
    </Link>
  );
}

export function AppShell({ children, apiReady, runId, jobFacets }: { children: React.ReactNode; apiReady: boolean; runId?: string; jobFacets: JobFacets }) {
  const [open, setOpen] = useState(false);
  const pathname = usePathname();
  const router = useRouter();
  const searchParams = useSearchParams();
  const scope = searchParams.get("scope") ?? "all";
  const scopeEnabled = !pathname.startsWith("/dashboard/quality") && !pathname.startsWith("/dashboard/pipeline");
  const role = searchParams.get("role") ?? "";
  const location = searchParams.get("location") ?? "";
  const country = searchParams.get("country") ?? "";
  const city = searchParams.get("city") ?? "";
  const salaryMin = searchParams.get("salary_min") ?? "";
  const salaryMax = searchParams.get("salary_max") ?? "";
  const selectedMarket = jobFacets.countries.find((market) => market.country_code === country);
  const salaryOptions = salaryBands[country] ?? [];
  const salaryCurrency = selectedMarket?.currency || "USD";
  useEffect(() => {
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape") setOpen(false);
    }
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, []);
  useEffect(() => {
    const frame = window.requestAnimationFrame(() => {
      document.querySelectorAll<HTMLElement>(".data-table-wrap").forEach((tableRegion) => {
        if (!tableRegion.hasAttribute("tabindex")) tableRegion.tabIndex = 0;
        if (!tableRegion.hasAttribute("role")) tableRegion.setAttribute("role", "region");
        if (!tableRegion.hasAttribute("aria-label")) tableRegion.setAttribute("aria-label", "Scrollable data table");
      });
    });
    return () => window.cancelAnimationFrame(frame);
  }, [pathname]);

  function changeScope(value: string) {
    const params = new URLSearchParams(searchParams.toString());
    params.set("scope", value);
    router.replace(`${pathname}?${params.toString()}`);
  }
  function changeRole(value: string) {
    const params = new URLSearchParams(searchParams.toString());
    if (value) params.set("role", value);
    else params.delete("role");
    router.replace(`${pathname}?${params.toString()}`);
  }
  function changeLocation(value: string) {
    changeFilter("location", value);
  }
  function changeCountry(value: string) {
    const params = new URLSearchParams(searchParams.toString());
    if (value) params.set("country", value);
    else params.delete("country");
    params.delete("city");
    params.delete("location");
    params.delete("salary_min");
    params.delete("salary_max");
    router.replace(`${pathname}?${params.toString()}`);
  }
  function changeCity(value: string) {
    changeFilter("city", value);
  }
  function changeSalaryMinimum(value: string) {
    const params = new URLSearchParams(searchParams.toString());
    if (value) params.set("salary_min", value);
    else params.delete("salary_min");
    const currentMaximum = Number(params.get("salary_max"));
    if (value && currentMaximum && currentMaximum < Number(value)) params.delete("salary_max");
    router.replace(`${pathname}?${params.toString()}`);
  }
  function changeSalaryMaximum(value: string) {
    const params = new URLSearchParams(searchParams.toString());
    if (value) params.set("salary_max", value);
    else params.delete("salary_max");
    const currentMinimum = Number(params.get("salary_min"));
    if (value && currentMinimum && currentMinimum > Number(value)) params.delete("salary_min");
    router.replace(`${pathname}?${params.toString()}`);
  }
  function changeFilter(name: string, value: string) {
    const params = new URLSearchParams(searchParams.toString());
    if (value) params.set(name, value);
    else params.delete(name);
    router.replace(`${pathname}?${params.toString()}`);
  }
  function resetFilters() {
    router.replace(pathname);
  }

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">Skip to main content</a>
      <button type="button" className="mobile-menu" onClick={() => setOpen(true)} aria-label="Open navigation" aria-expanded={open} aria-controls="dashboard-navigation">
        <Menu size={20} />
      </button>
      {open && <button type="button" className="sidebar-backdrop" onClick={() => setOpen(false)} aria-label="Close navigation" />}
      <aside id="dashboard-navigation" className={`sidebar ${open ? "open" : ""}`}>
        <div className="sidebar-head">
          <Link href="/" className="brand" onClick={() => setOpen(false)}>
            <span className="brand-mark"><BarChart3 size={17} /></span>
            <span>SkillSync</span>
          </Link>
          <button type="button" className="sidebar-close" onClick={() => setOpen(false)} aria-label="Close navigation"><X size={18} /></button>
        </div>
        <div className="workspace-pill">
          <span className="workspace-icon"><BriefcaseBusiness size={16} /></span>
          <span><strong>Technology careers</strong><small>Market workspace</small></span>
        </div>
        <nav aria-label="Dashboard">
          <span className="nav-heading">Workspace</span>
          {navItems.map((item) => <NavLink key={item.href} {...item} onClick={() => setOpen(false)} />)}
        </nav>
        <div className="sidebar-foot">
          <div className={`api-state ${apiReady ? "ready" : "offline"}`}><span />{apiReady ? "API connected" : "API unavailable"}</div>
          {runId && <small>Run {runId}</small>}
          <Link href="/methodology"><BookOpen size={15} /> Methodology</Link>
          <Link href="/"><ChevronLeft size={15} /> Back to site</Link>
        </div>
      </aside>
      <main className="app-main">
        <header className="app-topbar">
          <div className="topbar-summary">
            <span className="eyebrow"><Sparkles size={13} /> Technology market workspace</span>
            <span className={`connection-state ${apiReady ? "ready" : "offline"}`}><i />{apiReady ? `Latest run ${runId ?? "available"}` : "API unavailable"}</span>
          </div>
          {scopeEnabled && <div className="workspace-filters" aria-label="Dashboard filters">
            <div className="topbar-actions">
              <label className="scope-control"><span>Data scope</span><select value={scope} onChange={(event) => changeScope(event.target.value)}><option value="demo">Reliable demo</option><option value="live">Verified live</option><option value="curated">Curated snapshot</option><option value="all">All collected sources</option></select></label>
              <label className="scope-control"><span>Role family</span><select value={role} onChange={(event) => changeRole(event.target.value)}><option value="">All technology roles</option>{roleFamilies.map((family) => <option key={family} value={family}>{family}</option>)}</select></label>
              <details className="advanced-filter-menu">
                <summary><MapPin size={14} /> Location & salary</summary>
                <div className="advanced-filter-panel">
                  <div className="advanced-filter-heading"><strong>Refine job results</strong><span>{selectedMarket?.salary_records ?? jobFacets.salary_records} postings include salary data</span></div>
                  <label className="filter-control"><span><MapPin size={13} /> Country</span><select value={country} onChange={(event) => changeCountry(event.target.value)}><option value="">Choose a country</option>{jobFacets.countries.map((market) => <option key={market.country_code} value={market.country_code}>{market.country} ({market.job_count}, {sampleConfidenceLabels[market.sample_confidence]})</option>)}</select></label>
                  <label className="filter-control"><span>City</span><select value={city} onChange={(event) => changeCity(event.target.value)} disabled={!selectedMarket}><option value="">All cities</option>{selectedMarket?.cities.map((item) => <option key={item.city} value={item.city}>{item.city} ({item.job_count})</option>)}</select></label>
                  <div className="salary-filter-grid">
                    <label className="filter-control"><span><CircleDollarSign size={13} /> Minimum</span><select value={salaryMin} onChange={(event) => changeSalaryMinimum(event.target.value)} disabled={!selectedMarket}><option value="">No minimum</option>{salaryOptions.map((amount) => <option key={amount} value={amount}>{formatSalary(amount, salaryCurrency)}</option>)}</select></label>
                    <label className="filter-control"><span>Maximum</span><select value={salaryMax} onChange={(event) => changeSalaryMaximum(event.target.value)} disabled={!selectedMarket}><option value="">No maximum</option>{salaryOptions.map((amount) => <option key={amount} value={amount}>{formatSalary(amount, salaryCurrency)}</option>)}</select></label>
                  </div>
                  <small>{jobFacets.salary_note}</small>
                </div>
              </details>
            </div>
            <div className="active-filters" aria-live="polite">
              {scope !== "all" && <button type="button" className="active-filter" onClick={() => changeScope("all")} aria-label={`Remove ${scopeLabels[scope]} data filter`}>{scopeLabels[scope]} <X size={12} /></button>}
              {role && <button type="button" className="active-filter" onClick={() => changeRole("")} aria-label={`Remove ${role} role filter`}>{role} <X size={12} /></button>}
              {country && <button type="button" className="active-filter" onClick={() => changeCountry("")} aria-label={`Remove ${selectedMarket?.country ?? country} country filter`}>{selectedMarket?.country ?? country} <X size={12} /></button>}
              {city && <button type="button" className="active-filter" onClick={() => changeCity("")} aria-label={`Remove ${city} city filter`}>{city} <X size={12} /></button>}
              {location && <button type="button" className="active-filter" onClick={() => changeLocation("")} aria-label={`Remove ${location} location filter`}>{location} <X size={12} /></button>}
              {salaryMin && <button type="button" className="active-filter" onClick={() => changeSalaryMinimum("")} aria-label="Remove minimum salary filter">From {formatSalary(Number(salaryMin), salaryCurrency)} <X size={12} /></button>}
              {salaryMax && <button type="button" className="active-filter" onClick={() => changeSalaryMaximum("")} aria-label="Remove maximum salary filter">Up to {formatSalary(Number(salaryMax), salaryCurrency)} <X size={12} /></button>}
              {(scope !== "all" || role || country || city || location || salaryMin || salaryMax) && <button type="button" className="reset-filters" onClick={resetFilters}><RotateCcw size={12} /> Reset</button>}
            </div>
          </div>
          }
        </header>
        {!apiReady && <div className="service-alert" role="alert"><Activity size={16} /><span><strong>The data service is offline.</strong> Start FastAPI, then refresh this page. Previously rendered pages may show empty fallback values.</span></div>}
        <div id="main-content" className="app-content" tabIndex={-1}>{children}</div>
      </main>
    </div>
  );
}
