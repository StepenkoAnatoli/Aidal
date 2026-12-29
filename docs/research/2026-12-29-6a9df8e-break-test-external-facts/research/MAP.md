# MAP - topic decomposition

## Topic

Facts the break test of Aidal PR 37 at 6a9df8e could not observe: how GitHub Actions runs a shell: python step, whether the github context carries the token, case in workflow keys, reusable workflows in another repository and action paths; whether IPython's %time, %timeit and %prun run their statement as Python and how it joins a continued ! or % line; the OpenPGP and PuTTY private key headers

## Subtopics

Statuses are blank on purpose: phase 0 gathers material, it does not judge. Mark each
row COVERED (cite the U-## rows that cover it), DISMISSED (reason required - dismissing
is fine, omitting is not), or GAP, and add topic-specific subtopics where the checklist
is not enough.

| ID | Subtopic | Why it matters | Status | Covered by |
|---|---|---|---|---|
| D-1 | Access model | Public pages, an official API, an auth-walled app, or a paywall - each is a different collection design | DISMISSED | public documentation pages, two tools' source files at a release tag, an RFC and a manual; no access design |
| D-2 | Auth and credentials | What accounts, keys, or logins the collection and the product need, and who holds them | DISMISSED | no credentials: keyless fetches of public pages |
| D-3 | Rate limits and quotas | Caps every cadence in the design, and caps the research collection itself | DISMISSED | each page collected once |
| D-4 | ToS, licensing, legality of the intended use | A prohibition on automated collection, storage, or display ends the design for that source - and sometimes the project | DISMISSED | facts cited from the owners' own pages; nothing is redistributed |
| D-5 | Data schema and its stability | How the data is shaped, and how often the source changes the shape without asking | DISMISSED | no data schema: facts about program and platform behaviour and two file formats |
| D-6 | Freshness and staleness | How fast the data goes stale, and what staleness costs the product that depends on it | COVERED | U-3, U-4 (IPython at the 9.0.0 tag the check cites, and the version ipython.readthedocs.io/en/stable serves), U-7 (RFC 9580, the current OpenPGP RFC; the PuTTY manual's latest release); the docs.github.com pages are as served on 2026-12-29 |
| D-7 | Cost at expected volume | The economics at real usage, not the pricing page's first row - this decides viability | DISMISSED | no cost: keyless transport |
| D-8 | Runtime and platform limits | Where this actually executes - OS, runtime version, desktop app, cloud - and what those limits forbid | COVERED | U-1, U-2, U-5, U-6 (GitHub-hosted Actions), U-3, U-4 (IPython), U-7 (OpenPGP implementations, PuTTY) |
| D-9 | Output obtainability | Does the data your stated "done" depends on exist, and can you actually get it? Load-bearing: a project whose output cannot be produced should die in phase 1, not phase 2 | COVERED | U-1 to U-7 |
| S-1 | Whether GitHub Actions runs a step's `run` text with Python when the step sets `shell: python` (fact of H2) | H2: a `shell: python` step's alias or loader-as-a-value gives no problem from `loading_problems` or `workflow_problems`; it is a defect only if GitHub runs that text as Python | COVERED | U-1 |
| S-2 | Whether the `github` context holds `github.token`, so that `toJSON(github)` renders it, and what GitHub says of printing whole contexts (fact of H3) | H3: four whole-context forms give no "uses a secret" | COVERED | U-2 |
| S-3 | Whether IPython's `%time`, `%timeit` and `%prun` run their statement as Python in the user's namespace, and whether `%%timeit` runs setup code given with `-s` (fact of H5) | H5: six magic forms give no problem; the check reads `%` lines as shell text | COVERED | U-3 |
| S-4 | Whether IPython joins a `!` or `%` line that ends in a backslash with the next line before running it (fact of H9) | H9: a cell with a continued `!` line gives 0 problems | COVERED | U-4 |
| S-5 | Whether GitHub reads workflow keys (`uses`, `permissions`), event names (`pull_request_target`) and permission levels without regard to case (fact of H18) | H18: six other-case forms give no problem; each is a false pass only if GitHub accepts it | COVERED | U-5 |
| S-6 | Whether a job may call a reusable workflow in another repository, whose code then runs, and whether GitHub documents the `{owner}/{repo}/{path}@{ref}` action form that `actions/checkout/.@v4` takes (fact of H20) | H20: a remote reusable workflow and `actions/checkout/.@v4` give no problem | COVERED | U-6 |
| S-7 | The armor header line of an OpenPGP private key block and the first line of a PuTTY `.ppk` file (fact of H14) | H14: a PGP private key block and a PuTTY private key file give no "private key" | COVERED | U-7 |

## Coverage notes (per dimension)

_One short paragraph per row once it has a status: what was established, and what the
status rests on._

- D-1 to D-5, D-7: dismissed; every source is a public page fetched once, keyless, for a fact about behaviour or a file format.
- D-6: docs.github.com is unversioned (as served 2026-12-29); IPython is read at two versions, the 9.0.0 source the check cites (E-10 to E-12) and the 9.19.0 the stable docs serve (E-09, E-13); the 9.19.0 source was not reachable (HTTP 404 for the tag); RFC 9580 is current and RFC 4880 is the one it obsoletes; PuTTY's manual is 0.85.
- D-8, D-9: U-1 to U-4 and U-7 closed from owners' pages; U-5 not established (no page says); U-6 half established (the path `.` is not documented).
- S-1 to S-7: one unknown each; their answers are in research/DISCOVERY.md and research/BRIEF.md.

## Candidate material

Gathered 2026-12-29.

_No material gathered - run without `--dry-run`, or add URLs to `research/plan.json`._

