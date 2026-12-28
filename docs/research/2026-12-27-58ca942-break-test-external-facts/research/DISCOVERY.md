# Discovery Contract - Facts the break test of Aidal PR 35 at 58ca942 could not observe: the MASSIVE 1.1 archive, its README link, licence, notice and changelog, the MASSIVE paper's Table 8 and citations, CC BY 4.0 and scikit-learn's macro F1

Started 2026-12-28. This file is the definition of "enough information to build".
`node "/home/user/Fetchproof/fetchproof/bin/preflight.mjs"` reads it and blocks the build until every unknown
below is either `CLOSED` with evidence or `KNOWN-UNKNOWN` with a verification step.

## Build intent

Nothing is built from this corpus. It holds the external facts that the break test of Aidal pull request #35 (head 58ca942) left NOT PROBED as H15: the source record and citations of MASSIVE 1.1 in the PR's model/HEBREW_FERTILITY.md and model/HEBREW_ROUTER.md. One unknown per fact, U-n for H15's fact n. Done means each is compared with the owner's own page (github.com/alexa/massive at the commit the document names, the archive's own URL, arxiv.org, creativecommons.org, scikit-learn.org at a release), or recorded as not established where no owner's page can be captured. No dataset text is captured: a page that quotes a MASSIVE utterance (the repository's README holds two example records; the paper's introduction holds an en-US test utterance) is not fetched, and every capture is checked for utterances before it is committed.

_What is being built, for whom, and what "done" means. One paragraph, concrete enough
that a builder who has never seen this project can tell whether the thing works._

## Unknowns

A fact belongs here when guessing it wrong changes the design: API limits and pricing,
auth model, data schemas, rate limits, licensing/ToS, platform behavior, current library
versions, competitor pricing, data availability.

Status is exactly one of:
- `CLOSED` - proven by an `E-##` row in `research/EVIDENCE.md` (which must point at cached raw text).
- `KNOWN-UNKNOWN` - unreachable now; the `Evidence` cell names the day-one verification step.

Anything else (`OPEN`, blank, "in progress") fails the gate.

| ID | Unknown | Why it blocks the build | Status | Evidence |
|---|---|---|---|---|
| U-1 | Does amazon-massive-dataset-1.1.tar.gz hold the members 1.1/LICENSE, 1.1/NOTICE.md, 1.1/CITATION.md, 1.1/CHANGELOG.md, 1.1/data/he-IL.jsonl and 1.1/data/en-US.jsonl? (H15 fact 1) | HEBREW_FERTILITY.md:263-264's tar command names them | KNOWN-UNKNOWN | Not in this corpus: the archive is a 40 MB gzip, and the keyless transport keeps no binary body (ADR-0105) and reads none over 16 MiB (ADR-0082); no text page lists its members, and the kit was not pointed at the archive, which it would refuse unread. Day-one step: curl -sS -o a.tar.gz https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz and tar -tzf a.tar.gz, which prints member names only |
| U-2 | Is https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz the MASSIVE 1.1 link of the README of github.com/alexa/massive at f966f21846043aabef9b0f974fa7970027f43738? (H15 fact 2) | HEBREW_FERTILITY.md:304-305, hebrew_fertility.py:36 | KNOWN-UNKNOWN | Not in this corpus: the README holds two example dataset records, so it is not fetched, and the API listing of its blob, https://api.github.com/repos/alexa/massive/git/trees/f966f21846043aabef9b0f974fa7970027f43738, was refused (HTTP 403 from this session's GitHub proxy). Day-one step: git clone https://github.com/alexa/massive, then git show f966f21:README.md and grep -n for amazon-massive-dataset-1.1.tar.gz, which prints only the download line |
| U-3 | Is the archive at that URL 40,251,390 bytes, with sha256 4cba5faa11c71437928e17cb1b9b3d8b8e727e7ea363a3a9a8045e19c0491577, served with Last-Modified 7 November 2022? (H15 fact 3) | HEBREW_FERTILITY.md:306-307 | KNOWN-UNKNOWN | Not in this corpus: the bucket listing, https://amazon-massive-nlu-dataset.s3.amazonaws.com/?list-type=2&prefix=amazon-massive-dataset-1.1, answered HTTP 403 (no public listing) and the archive is binary. Outside the kit, one HEAD request on 2026-12-28 answered Content-Length 40251390 and Last-Modified Mon, 07 Nov 2022 16:55:04 GMT, with a multipart ETag that gives no sha256. Day-one step: U-1 download, then sha256sum a.tar.gz |
| U-4 | Does the archive's LICENSE read "Copyright Amazon.com Inc. or its affiliates." followed by CC BY 4.0, and does NOTICE.md say MASSIVE translates and localizes SLURP's English text, includes some of it, and that SLURP is CC BY 4.0? (H15 fact 4) | HEBREW_FERTILITY.md:315-317, HEBREW_ROUTER.md:261-265 | KNOWN-UNKNOWN | Half established. E-01, the repository's NOTICE.md (not the archive's), states CC BY 4.0 with the Amazon copyright, the localizing and translating of SLURP's English text into 50 languages, and SLURP under CC BY 4.0; not that MASSIVE includes some of SLURP's text. E-02 is the repository's Apache 2.0 LICENSE.txt, not the archive's LICENSE. Day-one step: after U-1, tar -xzf a.tar.gz 1.1/LICENSE 1.1/NOTICE.md, check both against hebrew_fertility.py FILES, then read them |
| U-5 | Does CHANGELOG.md say that 1.1 (2022-11-16) added ca-ES? (H15 fact 5) | HEBREW_FERTILITY.md:318 | KNOWN-UNKNOWN | Not in this corpus: the repository has no CHANGELOG.md at f966f21 (https://raw.githubusercontent.com/alexa/massive/f966f21846043aabef9b0f974fa7970027f43738/CHANGELOG.md answered HTTP 404); it is only in the archive. Day-one step: after U-1, tar -xzf a.tar.gz 1.1/CHANGELOG.md and compare its sha256 with HEBREW_FERTILITY.md, then read it |
| U-6 | Does arXiv:2204.08582v2 Table 8 give he-IL intent accuracy 84.6 +- 1.3 (mT5 text-to-text), 86.2 +- 1.2 (mT5 encoder), 85.9 +- 1.3 (XLM-R), and 64.7, 64.0, 73.2 zero-shot from en-US? (H15 fact 6) | HEBREW_ROUTER.md:155-158 | KNOWN-UNKNOWN | Not in this corpus: E-03 shows v2 (17 June 2022); Table 8 is in the paper body, whose PDF the keyless transport refuses and whose HTML rendering holds the introduction's en-US test utterance. Day-one step: open https://arxiv.org/pdf/2204.08582v2 and read Table 8, row he-IL |
| U-7 | Are the MASSIVE paper's sixteen authors and title, and the SLURP paper's four authors, title and venue (EMNLP 2020), as HEBREW_ROUTER.md:258-268 gives them? (H15 fact 7) | the attribution text the router would ship | CLOSED | E-03, E-04 |
| U-8 | Does CC BY 4.0 allow commercial use, with attribution? (H15 fact 8, C25) | HEBREW_ROUTER.md:246, HEBREW_FERTILITY.md:316 | CLOSED | E-05 |
| U-9 | Does scikit-learn's f1_score with average="macro" and labels= the gold intents average unweighted per-label F1 over exactly those labels, leaving a predicted-only label out of the mean and giving 0 to a gold label never predicted correctly? (H15 fact 9, C24) | HEBREW_ROUTER.md:177-180 defines the router's measure by it | CLOSED | E-06 |

## Questions for the human (maximum 3)

Intent questions only - things no document can answer. Facts never go here; they go in
the table above. If a question's answer is in public documentation, it is a research
task, not a question.

## Already decided

Locked decisions for this project. Do not revisit these without the human.
