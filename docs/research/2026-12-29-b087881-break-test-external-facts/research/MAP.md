# MAP - topic decomposition

## Topic

Facts the break test of Aidal PR 35 at b087881 could not observe: whether CPython on Windows can remove a file the same process holds open, and what os.replace guarantees on Windows

## Subtopics

Statuses are blank on purpose: phase 0 gathers material, it does not judge. Mark each
row COVERED (cite the U-## rows that cover it), DISMISSED (reason required - dismissing
is fine, omitting is not), or GAP, and add topic-specific subtopics where the checklist
is not enough.

| ID | Subtopic | Why it matters | Status | Covered by |
|---|---|---|---|---|
| D-1 | Access model | Public pages, an official API, an auth-walled app, or a paywall - each is a different collection design | DISMISSED | public pages: docs.python.org, CPython's files at tag v3.13.18 on raw.githubusercontent.com, and learn.microsoft.com; no access design |
| D-2 | Auth and credentials | What accounts, keys, or logins the collection and the product need, and who holds them | DISMISSED | no credentials: keyless fetches of public pages |
| D-3 | Rate limits and quotas | Caps every cadence in the design, and caps the research collection itself | DISMISSED | each page collected once, from one plan |
| D-4 | ToS, licensing, legality of the intended use | A prohibition on automated collection, storage, or display ends the design for that source - and sometimes the project | DISMISSED | no licence or terms question: the facts are how CPython and Windows behave, read from their owners' pages |
| D-5 | Data schema and its stability | How the data is shaped, and how often the source changes the shape without asking | DISMISSED | no data schema: code and documentation facts |
| D-6 | Freshness and staleness | How fast the data goes stale, and what staleness costs the product that depends on it | COVERED | U-1, U-2: CPython read at tag v3.13.18 and on docs.python.org/3.13; the Microsoft Learn pages carry no version and are dated by their capture |
| D-7 | Cost at expected volume | The economics at real usage, not the pricing page's first row - this decides viability | DISMISSED | no cost: keyless transport |
| D-8 | Runtime and platform limits | Where this actually executes - OS, runtime version, desktop app, cloud - and what those limits forbid | COVERED | U-1 (removing an open file on Windows against POSIX), U-2 (os.replace on Windows against POSIX) |
| D-9 | Output obtainability | Does the data your stated "done" depends on exist, and can you actually get it? Load-bearing: a project whose output cannot be produced should die in phase 1, not phase 2 | COVERED | U-1, U-2 |
| S-1 | Removing a file the same process holds open, on Windows: os.remove, os.unlink, Path.unlink, and the share mode CPython's open() uses (T3) | T3's cause: the he-IL training text left on disk on Windows | COVERED | U-1 |
| S-2 | os.replace: atomicity, and failure on Windows when the destination is open (T2) | T2's fix moves the model into place with os.replace | COVERED | U-2 |

## Coverage notes (per dimension)

D-6: CPython is read at tag v3.13.18, the release docs.python.org/3.13 is built for (E-01's title). The Microsoft Learn pages carry no version; MoveFileExW's says it was last updated 2023-06-01, and the others are dated by their capture.

D-8: the platform facts are documentation (E-01, E-02, E-07 to E-14) and CPython source (E-03 to E-06, E-15, E-16). Nothing was run on Windows.

D-9: U-1 is closed for whether the removal fails and which exception class results. The error code and the share mode of _wopen are inferred. U-2 is closed for what CPython and the docs guarantee; atomicity on Windows and MoveFileExW's behaviour with an open destination are not established.

D-1 to D-5, D-7: dismissed as above. These are public documentation and source pages, fetched once each, keyless.

## Candidate material

Gathered 2026-12-29.

_No material gathered - run without `--dry-run`, or add URLs to `research/plan.json`._

