# Rainbow website SEO audit workflow

This workflow is read-only and does not deploy, publish, modify website content, submit URLs to Google or touch CRM. It uses a standard Ubuntu GitHub-hosted runner in the public website repository, no secrets or paid APIs, no caches or uploaded artifacts, and has a 15-minute timeout. It retains reports in normal job logs and in the run summary. Standard runner usage is free for public repositories; do not enable paid services.

## Review and testing

- Pull requests targeting main and affecting the website or audit code run the existing source metadata and internal-link scans, seven regression tests, the normal local-only build, then the generated-HTML audit.
- The old source audit scripts print findings but do not exit nonzero on SEO findings. Inspect their logs. The new audit exits nonzero for structural errors such as missing pre-rendered pages, malformed XML or JSON-LD, noncanonical sitemap URLs, duplicate sitemap entries, missing title/description and index-blocking tags.
- Duplicate metadata, non-single H1, missing structured data and questionable internal links are warnings, not ranking predictions. The new audit checks sitemap pages, not every possible SPA route.
- Once merged with separate owner approval, manual dispatch can optionally check the live site with bounded HTTPS GET requests (first 100 sitemap URLs, maximum 6-second socket timeout, same-site redirects only). This does not prove Google indexing, validates only JSON syntax (not rich-result eligibility) and does not guarantee crawlability or search ranking. Transient/network errors are recorded as unverified warnings. The job may be limited by its overall timeout.
- Exact source baseline inspected 20 Dec 2026: 73 distinct sitemap URLs, no missing or extra configured routes, zero duplicate metadata/H1 and zero invalid canonical entries in existing metadata audit; one description length warning. The local static generator and new audit produced 73 pages with zero errors/warnings using checked-in template, not a full Vite build. Confirm the GitHub runner build separately.

## Daily scheduling (staged; not active until merged)

The proposed schedule is 05:05 IST (23:35 UTC previous day). The cron is configured on the review branch but not active until merged into main. Cloudflare Workers Builds is configured to deploy main for every changed path, using npx wrangler deploy. Do not merge until the owner explicitly approves that automatic production redeployment, or separately approves a safe deployment-path exclusion. GitHub Actions scheduling can run late or be inactivity-disabled; consume run timestamps rather than assuming daily success.

The existing ChatGPT **2. Rainbow Website SEO** task at 06:15 IST should inspect the latest completed scheduled run, verify the SHA, run time, conclusion and logs, report stale/missing runs, and use read-only fallback checks. Keep Search Console, weekly Lighthouse performance checking, article preparation and Maps/competitor work with the existing task; Lighthouse and GSC are not implemented in this workflow. Preserve the 07:00 IST reporting goal. No duplicate ChatGPT task or automatic deployment.

Owner approval of the audit schedule was received; separate explicit approval is required for merging because the production deploy trigger will run. Do not incur any charges.
