# Roadmap

SkillSync already covers multi-source ingestion, validation, scheduled orchestration, PostgreSQL loading, dbt models, API access, dashboard analysis, weekly briefings, and Power BI exports. The next releases focus on making its market evidence easier to verify and compare. New product surfaces come later.

## Current Release

The following capabilities are available today:

- Country, city, salary, role-family, and source-scope filters.
- Technology role coverage across data, software, engineering, AI/ML, consulting, and database roles.
- Source confidence labels, connector run logs, quality checks, and low-sample warnings.
- Skill demand, learning supply, opportunity scoring, role readiness, and skill co-occurrence analysis.
- Daily pipeline scheduling, warehouse-backed history support, and weekly market briefings.
- PostgreSQL loading, dbt star-schema models and tests, and Power BI reporting artifacts.

Some foundations are present but need stronger evidence before broad market comparisons are appropriate. The hosted history workflow still needs a managed PostgreSQL connection and several completed daily runs. Geography is filterable but not fully canonicalized, salary ranges are not consistently normalized across currencies and pay periods, and trend warnings use sample thresholds rather than formal uncertainty estimates.

## Release 2.6: Evidence Reliability

This release will improve the reliability of geographic, salary, role, and trend comparisons.

- Normalize country, region, city, remote scope, and seniority across job sources.
- Preserve original salary fields while adding normalized currency, pay period, and annual salary values.
- Use dated exchange rates when comparing salaries across countries.
- Add frozen parser fixtures for every external connector and update them when source contracts change.
- Build a labeled role fixture set and report classifier precision, recall, and confusion matrices by role family.
- Replace fallback growth assumptions once enough weekly history is available.
- Add minimum-sample rules and uncertainty indicators to trend claims.
- Show low-coverage warnings directly beside affected salary, geography, and trend charts.
- Evaluate skill co-occurrence clusters within each role category.

## Release 2.7: Warehouse Observability

This release will make the warehouse and BI layer independently reproducible in public CI.

- Run PostgreSQL integration tests against a temporary GitHub Actions service container.
- Execute `dbt build` in CI and publish its test evidence.
- Add dbt source freshness tests, row-count checks, and source-level observability.
- Create stable warehouse views for Power BI DirectQuery.
- Use the dbt marts as the authoritative analytical model to reduce metric drift between SQL and pandas exports.
- Keep CSV exports as a portable local fallback for Power BI Desktop users.

## Release 3.0: Personalization

Personalization follows the evidence and warehouse work so recommendations are based on dependable inputs.

- Add reusable role presets before introducing accounts or persistent sessions.
- Let users compare their current skills with a selected target role.
- Explain readiness scores, missing high-value skills, and recommended learning paths.
- Recommend certifications and practical projects using demand, confidence, and role relevance.
- Add saved profiles and cross-device sessions only when persistent career plans require them.

## Ongoing History

The weekly briefing already reports rising and declining skills, useful combinations, location demand, and learning recommendations. Its claims will become more prominent as daily snapshots accumulate. Until then, the interface should continue to disclose sample size, coverage, and the difference between curated and live data.
