# ThePlayingClub domain transition

The existing Architect Industries gaming platform is rebranded to **ThePlayingClub**. Domain registered by the owner with GoDaddy: **theplayingclub.com**.

**Existing production project — do not replace:** Vercel project [architect-industries/worldwidegames](https://vercel.com/architect-industries/worldwidegames), Git-connected repository [ArchitectIndustries/World-Wide-Games](https://github.com/ArchitectIndustries/World-Wide-Games). Existing production URL: https://worldwidegames.vercel.app/index.html.

## Complete activation in the existing Vercel project

1. Open the current Vercel project, Settings → Domains, and add both `theplayingclub.com` and `www.theplayingclub.com`. Configure the preferred canonical host (`theplayingclub.com`) and redirect www to it once verified.
2. In GoDaddy, manage DNS for the owned domain. Use **the exact A / CNAME / ownership TXT records shown by Vercel for each host**. Do not assume generic record values; remove only conflicting website host records. Preserve MX, SPF, DKIM, DMARC and unrelated TXT records for any email service.
3. Wait for DNS and TLS/HTTPS verification in Vercel; confirm both hostnames serve the intended existing project. Only then update canonical/og URL tags, Search Console, analytics and any public marketing links.
4. Retain `worldwidegames.vercel.app` as a legacy address during transition. Add a tested redirect after the new domain and HTTPS work, where feasible. The old domain remains a separate browser origin.
5. Browser localStorage and service-worker registrations are **origin-scoped**. The existing `wwg:` keys, manifest app ID and event contracts are preserved to avoid breaking current users on the old origin. Those keys do **not** transfer automatically to the new hostname. Guide returning players to export their platform profile on the old domain and import on the new domain; individual game saves may require additional title-specific migration.
6. Run production smoke tests on homepage, search, individual game pages, game iframes, local saves, offline handling, mobile view, app installation, cache refresh, privacy controls and game-event reporting before making the new host primary.

The public-facing brand change is distinct from renaming the GitHub repository slug or the Vercel project slug. Preserve those stable project identifiers and active automation until ownership, integrations, redirects and deployment triggers have been independently verified.

No domain transfer or purchase is necessary: GoDaddy remains registrar. This document does not claim the domain is connected, DNS is configured or the app is live on the new host.
