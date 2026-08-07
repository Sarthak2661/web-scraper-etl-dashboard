# Security Policy

## Supported Version

Security fixes are applied to the latest code on the `main` branch. Older tags are retained for
portfolio history and are not maintained separately.

## Reporting A Vulnerability

Please do not open a public issue for an unpatched vulnerability, exposed credential, or private
data leak.

Use GitHub's private vulnerability reporting option on the repository's **Security** tab when it is
available. Otherwise, contact the repository owner through the GitHub profile and include:

- the affected file, endpoint, dependency, or configuration;
- steps to reproduce the issue;
- the likely impact;
- any suggested mitigation;
- whether the issue is already public.

You should receive an acknowledgement within seven days. Confirmed issues will be prioritized by
impact and fixed on `main`; a security advisory will be published when disclosure is appropriate.

## Deployment Scope

SkillSync is a portfolio and local-development project. The default Docker, PostgreSQL, and Airflow
credentials are not production secrets. Replace them, restrict network exposure, configure HTTPS,
and add authentication before deploying the services to a public environment.

The GitHub-backed practice endpoint has a small in-process rate limit for local and single-instance
deployments. Public multi-instance deployments should enforce shared rate limits at an API gateway
or reverse proxy. Dataset APIs expose allow-listed CSV downloads and do not return host filesystem
paths.

Never commit `.env` files, API keys, database passwords, access tokens, resumes, or scraped personal
data. If a credential is exposed, revoke it before removing it from Git history.
