# MAP - topic decomposition

## Topic

Facts the break test of Aidal PR 35 at 58ca942 could not observe: the MASSIVE 1.1 archive, its README link, licence, notice and changelog, the MASSIVE paper's Table 8 and citations, CC BY 4.0 and scikit-learn's macro F1

## Subtopics

Statuses are blank on purpose: phase 0 gathers material, it does not judge. Mark each
row COVERED (cite the U-## rows that cover it), DISMISSED (reason required - dismissing
is fine, omitting is not), or GAP, and add topic-specific subtopics where the checklist
is not enough.

| ID | Subtopic | Why it matters | Status | Covered by |
|---|---|---|---|---|
| D-1 | Access model | Public pages, an official API, an auth-walled app, or a paywall - each is a different collection design | DISMISSED | public pages: a GitHub repository at a commit, an S3 bucket, arXiv, creativecommons.org, scikit-learn.org; no access design |
| D-2 | Auth and credentials | What accounts, keys, or logins the collection and the product need, and who holds them | DISMISSED | no credentials: keyless fetches of public pages |
| D-3 | Rate limits and quotas | Caps every cadence in the design, and caps the research collection itself | DISMISSED | each page collected once |
| D-4 | ToS, licensing, legality of the intended use | A prohibition on automated collection, storage, or display ends the design for that source - and sometimes the project | COVERED | U-4 (the archive's LICENSE and NOTICE.md) and U-8 (what CC BY 4.0 allows): the licence facts the PR states |
| D-5 | Data schema and its stability | How the data is shaped, and how often the source changes the shape without asking | DISMISSED | the archive's data files are not read here; the dataset's schema is not a fact this break test rests on |
| D-6 | Freshness and staleness | How fast the data goes stale, and what staleness costs the product that depends on it | COVERED | U-2 (the README at commit f966f21), U-3 (the archive as served on 2026-12-28), U-6 (the paper at v2), U-9 (scikit-learn at the 1.7 release) |
| D-7 | Cost at expected volume | The economics at real usage, not the pricing page's first row - this decides viability | DISMISSED | no cost: keyless transport |
| D-8 | Runtime and platform limits | Where this actually executes - OS, runtime version, desktop app, cloud - and what those limits forbid | DISMISSED | no runtime limit is asked about; the facts are about documents and an archive |
| D-9 | Output obtainability | Does the data your stated "done" depends on exist, and can you actually get it? Load-bearing: a project whose output cannot be produced should die in phase 1, not phase 2 | COVERED | U-1 to U-9 |
| S-1 | The members of amazon-massive-dataset-1.1.tar.gz (H15 fact 1) | HEBREW_FERTILITY.md:263-264 extracts six members by path | COVERED | U-1 |
| S-2 | Where the archive's URL comes from: the README of github.com/alexa/massive at f966f21 (H15 fact 2) | HEBREW_FERTILITY.md:304-305 and hebrew_fertility.py:36 cite it | COVERED | U-2 |
| S-3 | The archive's size, sha256 and Last-Modified as served (H15 fact 3) | HEBREW_FERTILITY.md:306-307 and the reproduction recipe pin them | COVERED | U-3 |
| S-4 | The wording of the archive's LICENSE and NOTICE.md (H15 fact 4) | HEBREW_FERTILITY.md:315-317 and HEBREW_ROUTER.md:261-265 quote them for attribution | COVERED | U-4 |
| S-5 | CHANGELOG.md's entry for 1.1 (H15 fact 5) | HEBREW_FERTILITY.md:318 says what 1.1 changed | COVERED | U-5 |
| S-6 | arXiv:2204.08582v2 Table 8, the he-IL intent accuracies (H15 fact 6) | HEBREW_ROUTER.md:155-158 reports them as the reference point | COVERED | U-6 |
| S-7 | The MASSIVE and SLURP papers' authors and titles (H15 fact 7) | HEBREW_ROUTER.md:258-268, the attribution text | COVERED | U-7 |
| S-8 | Whether CC BY 4.0 allows commercial use with attribution (H15 fact 8, C25) | HEBREW_ROUTER.md:246 and HEBREW_FERTILITY.md:316 say so | COVERED | U-8 |
| S-9 | scikit-learn's f1_score with average="macro" and labels= (H15 fact 9, C24) | HEBREW_ROUTER.md:177-180 defines intent macro-F1 by it | COVERED | U-9 |

## Coverage notes (per dimension)

_One short paragraph per row once it has a status: what was established, and what the
status rests on._

## Candidate material

Gathered 2026-12-28.

_No material gathered - run without `--dry-run`, or add URLs to `research/plan.json`._

