# MAP - topic decomposition

## Topic

Facts the break test of Aidal PR 31 at 4fe9b44 could not observe: how Python 3.13 writes a newline in a text file opened with no newline argument, and whether Path.write_text takes one

## Subtopics

Statuses are blank on purpose: phase 0 gathers material, it does not judge. Mark each
row COVERED (cite the U-## rows that cover it), DISMISSED (reason required - dismissing
is fine, omitting is not), or GAP, and add topic-specific subtopics where the checklist
is not enough.

| ID | Subtopic | Why it matters | Status | Covered by |
|---|---|---|---|---|
| D-1 | Access model | Public pages, an official API, an auth-walled app, or a paywall - each is a different collection design | DISMISSED | public documentation source files of CPython; no access design |
| D-2 | Auth and credentials | What accounts, keys, or logins the collection and the product need, and who holds them | DISMISSED | no credentials: keyless fetches of public pages |
| D-3 | Rate limits and quotas | Caps every cadence in the design, and caps the research collection itself | DISMISSED | two pages, each collected once |
| D-4 | ToS, licensing, legality of the intended use | A prohibition on automated collection, storage, or display ends the design for that source - and sometimes the project | DISMISSED | a fact cited from the owner's own documentation; nothing is redistributed |
| D-5 | Data schema and its stability | How the data is shaped, and how often the source changes the shape without asking | DISMISSED | no data schema: a fact about program behaviour |
| D-6 | Freshness and staleness | How fast the data goes stale, and what staleness costs the product that depends on it | COVERED | U-1 and U-2 pinned to CPython's v3.13.0 tag (CI and the Aidal checks run Python 3.13) |
| D-7 | Cost at expected volume | The economics at real usage, not the pricing page's first row - this decides viability | DISMISSED | no cost: keyless transport |
| D-8 | Runtime and platform limits | Where this actually executes - OS, runtime version, desktop app, cloud - and what those limits forbid | COVERED | U-1: the owner builds on Windows (paths on E:); U-2: Python 3.13 |
| D-9 | Output obtainability | Does the data your stated "done" depends on exist, and can you actually get it? Load-bearing: a project whose output cannot be produced should die in phase 1, not phase 2 | COVERED | U-1, U-2 |
| S-1 | What a text file opened for writing with no `newline` argument writes for `\n` on Windows | H6: build_v9_english.py wrote the corpus, counts, lock, arm files and arms.json so; their hashes are recorded and compared | COVERED | U-1 |
| S-2 | Whether `Path.write_text` and `Path.open` take a `newline` argument at Python 3.13 | H6's fix passes `newline="\n"` to both | COVERED | U-2 |

## Coverage notes (per dimension)

_One short paragraph per row once it has a status: what was established, and what the
status rests on._

## Candidate material

Gathered 2026-12-28.

_No material gathered - run without `--dry-run`, or add URLs to `research/plan.json`._

