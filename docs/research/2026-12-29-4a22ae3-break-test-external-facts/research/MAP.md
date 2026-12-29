# MAP - topic decomposition

## Topic

Facts the break test of Aidal PR 31 at 4a22ae3 could not observe: what modal 1.7.1's image calls put into the image (and whether a .git folder goes in), whether python -I leaves the script's directory off sys.path in 3.13, the published advisories that affect torch 2.8.0, and Taskmaster-1's domains (ride service among them)

## Subtopics

Statuses are blank on purpose: phase 0 gathers material, it does not judge. Mark each
row COVERED (cite the U-## rows that cover it), DISMISSED (reason required - dismissing
is fine, omitting is not), or GAP, and add topic-specific subtopics where the checklist
is not enough.

| ID | Subtopic | Why it matters | Status | Covered by |
|---|---|---|---|---|
| D-1 | Access model | Public pages, an official API, an auth-walled app, or a paywall - each is a different collection design | DISMISSED | public pages: modal.com, docs.python.org, and source files at tags on raw.githubusercontent.com (modal-labs/modal-client, python/cpython, google-research-datasets/Taskmaster); github.com was refused by this session's proxy (U-3), not by the owner |
| D-2 | Auth and credentials | What accounts, keys, or logins the collection and the product need, and who holds them | DISMISSED | no credentials: keyless fetches of public pages. The github.com refusals (HTTP 403) came from this session's proxy, which binds GitHub to configured repositories, not from a login |
| D-3 | Rate limits and quotas | Caps every cadence in the design, and caps the research collection itself | DISMISSED | each page collected once, in four runs of the plan; no rate limit was met |
| D-4 | ToS, licensing, legality of the intended use | A prohibition on automated collection, storage, or display ends the design for that source - and sometimes the project | DISMISSED | no licence or terms question is asked: the facts are how tools behave, read from their own sources, and a dataset's documented domains; no dataset file was fetched |
| D-5 | Data schema and its stability | How the data is shaped, and how often the source changes the shape without asking | COVERED | U-4 (Taskmaster-1's six domains, as its README documents them; no schema file was fetched) |
| D-6 | Freshness and staleness | How fast the data goes stale, and what staleness costs the product that depends on it | COVERED | U-1 (modal-client at tag py/v1.7.1, CI's pin; main also at 1.7.1 on 2026-12-29), U-2 (CPython at v3.13.18 and the rendered 3.13.18 pages), U-3 (advisories change over time; not captured), U-4 (Taskmaster's READMEs on master, retrieved 2026-12-29) |
| D-7 | Cost at expected volume | The economics at real usage, not the pricing page's first row - this decides viability | DISMISSED | no cost: keyless transport, nothing spent |
| D-8 | Runtime and platform limits | Where this actually executes - OS, runtime version, desktop app, cloud - and what those limits forbid | COVERED | U-1 (what a Modal container started by the launchers holds), U-2 (CPython 3.13's isolated mode and sys.path) |
| D-9 | Output obtainability | Does the data your stated "done" depends on exist, and can you actually get it? Load-bearing: a project whose output cannot be produced should die in phase 1, not phase 2 | COVERED | U-1, U-2 and U-4 closed from the owners' pages; U-3 is KNOWN-UNKNOWN (github.com refused here) |
| S-1 | Modal 1.7.1's image calls and include_source: what a container started by the repository's launchers holds, and whether a .git folder goes in (F4) | F4's fix does not read git at run time on that ground | COVERED | U-1 |
| S-2 | CPython 3.13's -I and sys.path: whether isolated mode leaves the script's directory off sys.path (PD-1) | PD-1's cause | COVERED | U-2 |
| S-3 | torch 2.8.0's published security advisories and their fixed versions (remaining risk 10) | remaining risk 10's contents | COVERED | U-3 (KNOWN-UNKNOWN) |
| S-4 | Taskmaster-1's domains, ride service among them (F1's context) | the context of F1 | COVERED | U-4 |

## Coverage notes (per dimension)

D-5: Taskmaster-1's README states six domains; the dialogue files and the ontology were not fetched, and no dialogue was read.

D-6: every fact is read at the version the run uses or names: modal-client at tag py/v1.7.1 (CI pins modal==1.7.1; the tag's files equal the installed 1.7.1 wheel's, outside the corpus), CPython v3.13.18 (this machine's 3.13 and the 3.13 docs' build), Taskmaster on master at retrieval. U-3 was not captured.

D-8: the platform facts are source and documentation; no Modal container was started and nothing was run under python -I here.

D-9: U-1, U-2 and U-4 are closed from the owners' pages. U-3 stays KNOWN-UNKNOWN: both GitHub advisory pages answered HTTP 403 from this session's proxy.

## Candidate material

Gathered 2026-12-29.

_No material gathered - run without `--dry-run`, or add URLs to `research/plan.json`._

