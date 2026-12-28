# MAP - topic decomposition

## Topic

Facts the break test of Aidal PR 37 at 1da422d could not observe: how GitHub Actions treats composite actions, tokens, expressions, case and YAML in workflows; whether IPython runs a cell magic's body; the torch advisory CVE-2025-32434; OpenSSH's default key file names

## Subtopics

Statuses are blank on purpose: phase 0 gathers material, it does not judge. Mark each
row COVERED (cite the U-## rows that cover it), DISMISSED (reason required - dismissing
is fine, omitting is not), or GAP, and add topic-specific subtopics where the checklist
is not enough.

| ID | Subtopic | Why it matters | Status | Covered by |
|---|---|---|---|---|
| D-1 | Access model | Public pages, an official API, an auth-walled app, or a paywall - each is a different collection design | DISMISSED | public documentation pages, a tool repository at a tag, an advisory and manual pages; no access design |
| D-2 | Auth and credentials | What accounts, keys, or logins the collection and the product need, and who holds them | DISMISSED | no credentials: keyless fetches of public pages |
| D-3 | Rate limits and quotas | Caps every cadence in the design, and caps the research collection itself | DISMISSED | each page collected once |
| D-4 | ToS, licensing, legality of the intended use | A prohibition on automated collection, storage, or display ends the design for that source - and sometimes the project | DISMISSED | facts cited from the owners' own pages; nothing is redistributed |
| D-5 | Data schema and its stability | How the data is shaped, and how often the source changes the shape without asking | DISMISSED | no data schema: facts about program and platform behaviour |
| D-6 | Freshness and staleness | How fast the data goes stale, and what staleness costs the product that depends on it | COVERED | U-3 (actions/checkout at the v4 tag the workflow uses), U-7 (IPython at the 9.0.0 tag), U-9 (OpenBSD-current manual); the docs.github.com pages are as served on 2026-12-28 |
| D-7 | Cost at expected volume | The economics at real usage, not the pricing page's first row - this decides viability | DISMISSED | no cost: keyless transport |
| D-8 | Runtime and platform limits | Where this actually executes - OS, runtime version, desktop app, cloud - and what those limits forbid | COVERED | U-1 to U-6 (GitHub-hosted Actions), U-7 (IPython), U-8 (torch below 2.6.0), U-9 (OpenSSH) |
| D-9 | Output obtainability | Does the data your stated "done" depends on exist, and can you actually get it? Load-bearing: a project whose output cannot be produced should die in phase 1, not phase 2 | COVERED | U-1 to U-9 |
| S-1 | Whether GitHub's workflow parser reads `:'` in a plain scalar, quoted commas in a flow mapping, double-quoted escapes, anchors and `!!str`, and explicit `? ` keys as standard YAML does (fact E1) | H1, H2, H4, H5, H6, H18: the check reads these shapes differently from a YAML parser; whether GitHub reads them as the parsers do decides whether each is a false pass | COVERED | U-1 |
| S-2 | Whether `format()`, `join()` and `fromJSON()` evaluate a `secrets.X` argument (fact E2) | H3: an expression naming `secrets.HF_TOKEN` after a `}` is not flagged | COVERED | U-2 |
| S-3 | A composite action's steps and the calling job's `GITHUB_TOKEN`; actions/checkout's `persist-credentials` default (fact E3) | H7, H2: a local composite action that checks out without `persist-credentials: false` passes the check | COVERED | U-3 |
| S-4 | Whether `github.token` is the token `secrets.GITHUB_TOKEN` names, and whether context names are matched without regard to case (fact E4) | H8: `github.token` and `Secrets.X` are not flagged | COVERED | U-4 |
| S-5 | Whether `uses:` owner/repo resolves without regard to case, and how inputs reach an action as `INPUT_<NAME>` (fact E5) | H9: `Actions/Checkout@v4` and an upper-case second input name pass | COVERED | U-5 |
| S-6 | Whether GitHub's workflow parser breaks lines at U+2028 and U+0085, as YAML 1.1 does, or not, as YAML 1.2 does (fact E6) | H10: a YAML 1.1 parser reads `pull_request_target` into `on` where the check does not | COVERED | U-6 |
| S-7 | Whether IPython runs a `%%capture` or `%%time` cell's body, `!` lines included (fact E7) | H17: a `%%` cell holding a `!` line is dropped from the Python reading | COVERED | U-7 |
| S-8 | CVE-2025-32434 / GHSA-53q9-r3pm-6pq6: `weights_only=True` in torch below 2.6.0 (fact E8) | H28: SECURITY.md:149 cites it for "before torch 2.6.0" | COVERED | U-8 |
| S-9 | OpenSSH's default key file names, `id_dsa`, `id_ecdsa_sk` and `id_ed25519_sk` among them (fact E9) | H23: SECURITY.md:167 says "SSH keys"; the check knows fewer names | COVERED | U-9 |

## Coverage notes (per dimension)

_One short paragraph per row once it has a status: what was established, and what the
status rests on._

## Candidate material

Gathered 2026-12-28.

_No material gathered - run without `--dry-run`, or add URLs to `research/plan.json`._

