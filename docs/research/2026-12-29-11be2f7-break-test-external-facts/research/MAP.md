# MAP - topic decomposition

## Topic

Facts the break test of Aidal PR 35 at 11be2f7 could not observe: which C++ errors SentencePiece 0.2.1's Python binding turns into exceptions, whether CPython 3.14's pathlib opens files through io.open, open()'s newline translation in text and binary mode, and SWIG's swigvarlink DeprecationWarning

## Subtopics

Statuses are blank on purpose: phase 0 gathers material, it does not judge. Mark each
row COVERED (cite the U-## rows that cover it), DISMISSED (reason required - dismissing
is fine, omitting is not), or GAP, and add topic-specific subtopics where the checklist
is not enough.

| ID | Subtopic | Why it matters | Status | Covered by |
|---|---|---|---|---|
| D-1 | Access model | Public pages, an official API, an auth-walled app, or a paywall - each is a different collection design | DISMISSED | public pages: source files at tags on raw.githubusercontent.com (google/sentencepiece, python/cpython, swig/swig) and docs.python.org; no access design |
| D-2 | Auth and credentials | What accounts, keys, or logins the collection and the product need, and who holds them | DISMISSED | no credentials: keyless fetches of public pages. GitHub issue pages were refused by this session's proxy (HTTP 403), not by a login |
| D-3 | Rate limits and quotas | Caps every cadence in the design, and caps the research collection itself | DISMISSED | each page collected once, in three runs of the plan |
| D-4 | ToS, licensing, legality of the intended use | A prohibition on automated collection, storage, or display ends the design for that source - and sometimes the project | DISMISSED | no licence or terms question: the facts are how tools behave, read from their own sources |
| D-5 | Data schema and its stability | How the data is shaped, and how often the source changes the shape without asking | DISMISSED | no data schema: code and documentation facts |
| D-6 | Freshness and staleness | How fast the data goes stale, and what staleness costs the product that depends on it | COVERED | U-1 (sentencepiece at tag v0.2.1, the version CI pins), U-2 (CPython at v3.14.6, v3.14.11 and v3.13.18), U-3 (CPython docs at v3.13.18), U-4 (SWIG at v4.3.0, v4.3.1, v4.4.0, v4.5.0 and master): each fact pinned to a version |
| D-7 | Cost at expected volume | The economics at real usage, not the pricing page's first row - this decides viability | DISMISSED | no cost: keyless transport |
| D-8 | Runtime and platform limits | Where this actually executes - OS, runtime version, desktop app, cloud - and what those limits forbid | COVERED | U-2 (CPython 3.14 against 3.13), U-3 (text mode on Windows against POSIX), U-4 (which Python raises the warning, which SWIG stops it) |
| D-9 | Output obtainability | Does the data your stated "done" depends on exist, and can you actually get it? Load-bearing: a project whose output cannot be produced should die in phase 1, not phase 2 | COVERED | U-1 to U-4 |
| S-1 | SentencePiece 0.2.1's Python binding: which C++ exceptions its SWIG wrapper turns into Python exceptions (F4, T4) | F4's cause and remaining risk 3's recommendation rest on it | COVERED | U-1 |
| S-2 | CPython 3.14's pathlib: does Path's open and its read and write methods still go through io.open (F9, T8) | the seam tests patch io.open; remaining risk 5 | COVERED | U-2 |
| S-3 | open()'s newline translation in text mode against binary mode (Not probed: Windows; F1) | F1's fix writes the training text in binary | COVERED | U-3 |
| S-4 | The swigvarlink DeprecationWarning: when CPython raises and prints it, and which SWIG release stops it (remaining risk 7) | the torch job prints it after OK from 27e1e12 on | COVERED | U-4 |

## Coverage notes (per dimension)

D-6: every fact is read at the version the run uses or names: sentencepiece v0.2.1 (CI's pin; the installed wheel's interface and wrapper match the tag's files), CPython v3.13.18 (the 3.13 this run's gates used), v3.14.6 (this machine's 3.14) and v3.14.11 (the release docs.python.org/3.14 names), SWIG v4.3.0 (the wrapper's generator) and the releases after it.

D-8: the platform facts are documentation (U-3) and source (U-2, U-4); nothing was run on Windows or on CPython 3.14 with sentencepiece.

D-9: U-1, U-2 and U-3 are closed from the owners' sources. U-4 is closed for when CPython raises the warning and which SWIG stops it; the CPython version that began raising it, the CPython issue, and why the torch job shows it from 27e1e12 on are not in the corpus.

## Candidate material

Gathered 2026-12-29.

_No material gathered - run without `--dry-run`, or add URLs to `research/plan.json`._

