import { createServer } from "node:http";

const countries = [
  market("IN", "India", "INR", 3, "demo_only", ["Bengaluru"]),
  market("US", "United States", "USD", 38, "directional", ["New York", "Seattle"]),
  market("GB", "United Kingdom", "GBP", 3, "demo_only", ["London"]),
];

const jobs = [
  {
    external_id: "job-1", source_name: "curated_technology_jobs", source_confidence: "curated_demo",
    title: "Analytics Engineer", company: "Northstar", location: "New York, United States",
    country_code: "US", country: "United States", city: "New York", role_category: "Analytics Engineer",
    role_family: "Data & Analytics", remote_type: "Hybrid", salary_min: 110000, salary_max: 145000,
    salary_currency: "USD", skills: "SQL|dbt|Python", url: "https://example.com/jobs/1",
  },
  {
    external_id: "job-2", source_name: "curated_technology_jobs", source_confidence: "curated_demo",
    title: "Data Platform Engineer", company: "Harbor", location: "Seattle, United States",
    country_code: "US", country: "United States", city: "Seattle", role_category: "Data Engineer",
    role_family: "Data & Analytics", remote_type: "Remote", salary_min: 135000, salary_max: 175000,
    salary_currency: "USD", skills: "SQL|Airflow|AWS", url: "https://example.com/jobs/2",
  },
];

const sqlSkill = {
  skill: "SQL", category: "Database", job_demand: 18, course_supply: 7, gap_score: 11,
  demand_score: 92, growth_score: 61, salary_premium_score: 72, course_supply_score: 45,
  saturation_score: 36, opportunity_index: 84, opportunity_label: "High-value",
  market_direction: "Growing", target_job_roles: "Data Engineer | Analytics Engineer",
  role_families: "Data & Analytics", onet_wage_median_annual: 112000,
  bls_growth_percent: 9, onet_soc_codes: "15-1243.00", onet_growth_outlook: "Bright outlook",
};

const server = createServer((request, response) => {
  const url = new URL(request.url ?? "/", "http://127.0.0.1:9100");
  let body;
  if (url.pathname === "/health") body = { status: "ok", latest_run_id: "e2e-run" };
  else if (url.pathname === "/kpis") body = { run_id: "e2e-run", job_postings: 38, course_listings: 14, unique_skills: 24, high_opportunity_skills: 8, high_value_skills: 11, historical_runs_available: 6, quality_warnings: 0, job_skill_coverage: 1, course_skill_coverage: 1, top_opportunity_skill: "SQL" };
  else if (url.pathname === "/job-facets") {
    const selectedCountry = url.searchParams.get("country");
    const scopedCountries = selectedCountry
      ? countries.filter((item) => item.country_code === selectedCountry).map((item) => ({ ...item, job_count: 2, salary_records: 2 }))
      : countries;
    body = { countries: scopedCountries, locations: [], salary_min: 50000, salary_max: 200000, salary_records: 44, salary_currency: "MIXED", salary_note: "Annual salary in the selected market currency." };
  }
  else if (url.pathname === "/jobs") body = jobs;
  else if (url.pathname === "/skill-gaps") body = [sqlSkill];
  else if (url.pathname === "/skills/SQL") body = { skill: "SQL", gap: sqlSkill, job_count: 18, course_count: 7, sample_jobs: jobs, sample_courses: [{ external_id: "course-1", source_name: "microsoft_learn_catalog", source_confidence: "live_verified", title: "Query data with SQL", platform: "Microsoft Learn", level: "Intermediate", skills: "SQL", role_families: "Data & Analytics", url: "https://learn.microsoft.com/" }] };
  else if (url.pathname === "/sources") body = [{ dataset: "jobs", source_name: "curated_technology_jobs", source_confidence: "curated_demo", record_count: 38 }];
  else body = [];
  response.writeHead(200, { "content-type": "application/json" });
  response.end(JSON.stringify(body));
});

server.listen(9100, "127.0.0.1");

function market(country_code, country, currency, job_count, sample_confidence, cityNames) {
  return {
    country_code, country, currency, job_count, salary_records: job_count,
    salary_min: 50000, salary_max: 200000, sample_confidence,
    sample_note: sample_confidence === "demo_only"
      ? "Too few postings for market-level conclusions; use this view to test the filters."
      : "Useful for directional exploration, but not representative labor-market research.",
    cities: cityNames.map((city) => ({ city, job_count: 1 })),
  };
}
