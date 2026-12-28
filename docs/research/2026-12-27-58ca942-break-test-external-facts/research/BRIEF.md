# Brief - Facts the break test of Aidal PR 35 at 58ca942 could not observe: the MASSIVE 1.1 archive, its README link, licence, notice and changelog, the MASSIVE paper's Table 8 and citations, CC BY 4.0 and scikit-learn's macro F1

_Auto-drafted 2026-12-28 by `bin/brief.mjs` from the corpus. Sections marked **TODO**
require the reviewing agent's judgement; everything else is assembled from evidence already
in `research/`. While a **TODO** remains, this brief is **not reviewed** and the
handoff is **not approved** - a structurally valid corpus, a reviewed one, and an
approved handoff are three different states._

Reviewed by: agent

**This is the phase-1 to phase-2 handoff.** **Gate: PASS.** The configured research checks passed. Disclosed known unknowns
and gate warnings still apply; PASS does not establish that every claim is correct.

**Gate warnings from this evaluation: 13.**

These findings apply to the whole corpus at the time of this evaluation. Re-run
preflight after edits; this list is not a fresh evaluation of the resulting document.

- **transport-provenance/transport-not-metered** (E-01): E-01 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-02): E-02 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-03): E-03 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-04): E-04 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-05): E-05 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-06): E-06 was collected by "http-keyless", not the metered Firecrawl CLI
- **capture-completeness/partial-only** (U-7): U-7 rests solely on partial captures (omitted: 2 sibling section(s) totalling ~23 words were outside the page's main content and are not in this capture; 2 sibling section(s) totalling ~23 words were outside the page's main content and are not in this capture)
- **capture-completeness/partial-only** (U-8): U-8 rests solely on partial captures (omitted: 5 sibling section(s) totalling ~136 words were outside the page's main content and are not in this capture)
- **capture-completeness/partial-only** (U-9): U-9 rests solely on partial captures (omitted: 1 sibling section(s) totalling ~9 words were outside the page's main content and are not in this capture)
- **collection-attempts/unknown-attempted** (U-1): U-1 is KNOWN-UNKNOWN with no recorded fetch attempt - an unreachable fact should have been reached for
- **corroboration/one-voice** (U-7): U-7 cites 2 rows and all are arxiv.org - a second reading of one source, which catches a misreading and not a source that is wrong about itself
- **corroboration/single-source** (U-8): U-8 rests on E-05 alone - one reading, so a correct source and a lucky one look the same
- **corroboration/single-source** (U-9): U-9 rests on E-06 alone - one reading, so a correct source and a lucky one look the same

Whoever you are - another agent, a different model, or a person - read this file
first. You should not need to re-research anything to start work. If something
here is not enough to build from, say which fact is missing rather than guessing
it: that is a phase-1 gap to close, not a phase-2 judgment call.

## The prior, registered before anything was collected

_Ledger seq 1, chained: neither this text nor its place before the evidence
can be changed now. Read it against the findings below - it may well be wrong, and a wrong
prior that was recorded in advance is worth more than a right one remembered afterwards._

> I expect: the GitHub API tree to be refused by this session's proxy (github.com/advisories was), leaving the README link (U-2) not established in the corpus. The S3 listing may be refused (AccessDenied) or list one key of 40251390 bytes last modified 2022-11-07 with a multipart ETag; the sha256 (U-3) and the member list (U-1) cannot come from any text page. The repository's NOTICE.md at f966f21 to equal the archive's member byte for byte, and to say MASSIVE was created by translating and localizing SLURP's English text into 50 languages and that SLURP is CC BY 4.0; LICENSE.txt in the repository may be the CC BY 4.0 text or Apache 2.0 for the code, so it may not settle the archive LICENSE's wording; CHANGELOG.md may not exist in the repository. CITATION.md to give the MASSIVE paper's title and the SLURP paper's authors and title. arXiv's abstract page to list sixteen authors from Jack FitzGerald to Prem Natarajan, and SLURP's to list Bastianelli, Vanzo, Swietojanski and Rieser with EMNLP 2020 in its comments; Table 8 cannot be captured without the paper's body. The CC BY 4.0 deed to say for any purpose, even commercially, with an attribution term. scikit-learn 1.7 to say macro is the unweighted mean of per-label metrics and that labels= sets the labels included.

## Intent

Nothing is built from this corpus. It holds the external facts that the break test of Aidal pull request #35 (head 58ca942) left NOT PROBED as H15: the source record and citations of MASSIVE 1.1 in the PR's model/HEBREW_FERTILITY.md and model/HEBREW_ROUTER.md. One unknown per fact, U-n for H15's fact n. Done means each is compared with the owner's own page (github.com/alexa/massive at the commit the document names, the archive's own URL, arxiv.org, creativecommons.org, scikit-learn.org at a release), or recorded as not established where no owner's page can be captured. No dataset text is captured: a page that quotes a MASSIVE utterance (the repository's README holds two example records; the paper's introduction holds an en-US test utterance) is not fetched, and every capture is checked for utterances before it is committed.

_What is being built, for whom, and what "done" means. One paragraph, concrete enough
that a builder who has never seen this project can tell whether the thing works._

## What we verified

| Claim | Source | Type |
|---|---|---|
| arXiv's page for 2204.08582v2: [quote: Title: MASSIVE: A 1M-Example Multilingual Natural Language Understanding Dataset with 51 Typologically-Diverse Languages] (line 27), [quote: by Jack FitzGerald and 15 other authors] (line 31); the authors line (29) lists Jack FitzGerald, Christopher Hench, Charith Peris, Scott Mackie, Kay Rottmann, Ana Sanchez, Aaron Nash, Liam Urbach, Vishesh Kakarala, Richa Singh, Swetha Ranganath, Laurie Crist, Misha Britan, Wouter Leeuwis, Gokhan Tur and Prem Natarajan, the sixteen of HEBREW_ROUTER.md:258-260 in the same order. v2 exists: [quote: Fri, 17 Jun 2022 17:19:15 UTC (411 KB)] (line 74). Table 8 is in the paper's body, not on this page: its PDF is binary, and its HTML rendering (linked at line 34) was not fetched because the paper's introduction holds an en-US test utterance. Line 169, the title of a blog in arXiv's trackbacks, holds a three-word run equal to one en-US train utterance: a generic phrase, not text from MASSIVE. _(partial capture)_ | E-03 `arxiv.org` (U-7) | P |
| arXiv's page for 2011.13205: [quote: Title: SLURP: A Spoken Language Understanding Resource Package] (line 27), [quote: by Emanuele Bastianelli and 3 other authors] (line 31), the authors line (29) naming Emanuele Bastianelli, Andrea Vanzo, Pawel Swietojanski and Verena Rieser, and [quote: Published at the 2020 Conference on Empirical Methods in Natural Language Processing (EMNLP-2020)] (line 43). As HEBREW_ROUTER.md:266-268 gives it. _(partial capture)_ | E-04 `arxiv.org` (U-7) | P |
| Creative Commons' deed for CC BY 4.0: under Share, [quote: medium or format for any purpose, even commercially.] (line 58), under Adapt, [quote: material for any purpose, even commercially.] (line 61), under the terms, Attribution: [quote: appropriate credit , provide a link to the license, and] indicate if changes were made (line 74). The deed says of itself [quote: It is not a license and has no legal value.] (line 113): it summarizes the legal code, which was not fetched. _(partial capture)_ | E-05 `creativecommons.org` (U-8) | P |
| scikit-learn's f1_score at the 1.7 release (served as 1.7.2, line 9): average 'macro' means [quote: Calculate metrics for each label, and find their unweighted] mean (line 114); labels is the set of labels to include, and [quote: Labels present in the data can be] excluded (line 85), while [quote: By default, all labels in ` y_true ` and ` y_pred ` are used in sorted order.] (line 89). Multiclass data is treated [quote: as a collection of binary problems, one for each] label (line 64), and F1 is 2TP / (2TP + FP + FN) (line 55). So with labels set to the gold intents the mean runs over exactly those, a label only ever predicted is left out, a prediction of it is a false negative for the true intent, and a gold intent with no true positive has F1 0: the convention of HEBREW_ROUTER.md:177-180. _(partial capture)_ | E-06 `scikit-learn.org` (U-9) | P |

## Contradictions and how they were resolved

- The repository's NOTICE.md at f966f21 (E-01) is not the archive's NOTICE.md: 501 bytes and another sha256 than the
  one `hebrew_fertility.py` pins for `1.1/NOTICE.md`. It agrees with the PR in substance (CC BY 4.0, the Amazon
  copyright, SLURP's English text localized and translated into 50 languages, SLURP under CC BY 4.0) but does not say
  that MASSIVE includes some of SLURP's text, which HEBREW_FERTILITY.md:317 and HEBREW_ROUTER.md:262-264 attribute to
  the archive's member. Resolved by not letting E-01 stand in for the member: U-4 stays half established.
- The repository's LICENSE.txt (E-02) is Apache 2.0, for the repository and code; the PR says the archive's LICENSE is
  CC BY 4.0. Not a disagreement: E-01 says the dataset is CC BY 4.0 and points at the LICENSE file in the dataset.
- Corroboration: U-7 rests on arXiv alone (two abstract pages), U-8 on Creative Commons' deed alone (the deed says it is
  not the licence; the legal code was not fetched), U-9 on scikit-learn's documentation at 1.7.2 alone.
- Outside this corpus, and not cited: one HEAD request to the archive's URL on 2026-12-28 answered Content-Length
  40251390 and Last-Modified Mon, 07 Nov 2022 16:55:04 GMT, as HEBREW_FERTILITY.md:306-307 says. Its ETag is a
  three-part multipart ETag, which gives no sha256 and could not be reproduced from the copy the PR's session saved, so
  it does not tie that copy to the served bytes. That copy agrees with the PR on the member paths, the sha256 and the
  members' wording; the PR session's saved README has the 1.1 download link in a sentence about MASSIVE 1.1 whose link
  text is "here"; its saved text of the v2 PDF has the he-IL row of Table 8 as HEBREW_ROUTER.md:155-157 gives it. None
  of these is a capture.
- The prior: right that the GitHub API and the bucket listing would be refused, that CHANGELOG.md is not in the
  repository, and on arXiv, the deed and scikit-learn; wrong that LICENSE.txt might be the CC BY text (it is Apache 2.0)
  and that the repository has a CITATION.md (404).

## Known unknowns

- **U-1** - Does amazon-massive-dataset-1.1.tar.gz hold the members 1.1/LICENSE, 1.1/NOTICE.md, 1.1/CITATION.md, 1.1/CHANGELOG.md, 1.1/data/he-IL.jsonl and 1.1/data/en-US.jsonl? (H15 fact 1)
  - Day-one verification: Not in this corpus: the archive is a 40 MB gzip, and the keyless transport keeps no binary body (ADR-0105) and reads none over 16 MiB (ADR-0082); no text page lists its members, and the kit was not pointed at the archive, which it would refuse unread. Day-one step: curl -sS -o a.tar.gz https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz and tar -tzf a.tar.gz, which prints member names only
- **U-2** - Is https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz the MASSIVE 1.1 link of the README of github.com/alexa/massive at f966f21846043aabef9b0f974fa7970027f43738? (H15 fact 2)
  - Day-one verification: Not in this corpus: the README holds two example dataset records, so it is not fetched, and the API listing of its blob, https://api.github.com/repos/alexa/massive/git/trees/f966f21846043aabef9b0f974fa7970027f43738, was refused (HTTP 403 from this session's GitHub proxy). Day-one step: git clone https://github.com/alexa/massive, then git show f966f21:README.md and grep -n for amazon-massive-dataset-1.1.tar.gz, which prints only the download line
- **U-3** - Is the archive at that URL 40,251,390 bytes, with sha256 4cba5faa11c71437928e17cb1b9b3d8b8e727e7ea363a3a9a8045e19c0491577, served with Last-Modified 7 November 2022? (H15 fact 3)
  - Day-one verification: Not in this corpus: the bucket listing, https://amazon-massive-nlu-dataset.s3.amazonaws.com/?list-type=2&prefix=amazon-massive-dataset-1.1, answered HTTP 403 (no public listing) and the archive is binary. Outside the kit, one HEAD request on 2026-12-28 answered Content-Length 40251390 and Last-Modified Mon, 07 Nov 2022 16:55:04 GMT, with a multipart ETag that gives no sha256. Day-one step: U-1 download, then sha256sum a.tar.gz
- **U-4** - Does the archive's LICENSE read "Copyright Amazon.com Inc. or its affiliates." followed by CC BY 4.0, and does NOTICE.md say MASSIVE translates and localizes SLURP's English text, includes some of it, and that SLURP is CC BY 4.0? (H15 fact 4)
  - Day-one verification: Half established. E-01, the repository's NOTICE.md (not the archive's), states CC BY 4.0 with the Amazon copyright, the localizing and translating of SLURP's English text into 50 languages, and SLURP under CC BY 4.0; not that MASSIVE includes some of SLURP's text. E-02 is the repository's Apache 2.0 LICENSE.txt, not the archive's LICENSE. Day-one step: after U-1, tar -xzf a.tar.gz 1.1/LICENSE 1.1/NOTICE.md, check both against hebrew_fertility.py FILES, then read them
- **U-5** - Does CHANGELOG.md say that 1.1 (2022-11-16) added ca-ES? (H15 fact 5)
  - Day-one verification: Not in this corpus: the repository has no CHANGELOG.md at f966f21 (https://raw.githubusercontent.com/alexa/massive/f966f21846043aabef9b0f974fa7970027f43738/CHANGELOG.md answered HTTP 404); it is only in the archive. Day-one step: after U-1, tar -xzf a.tar.gz 1.1/CHANGELOG.md and compare its sha256 with HEBREW_FERTILITY.md, then read it
- **U-6** - Does arXiv:2204.08582v2 Table 8 give he-IL intent accuracy 84.6 +- 1.3 (mT5 text-to-text), 86.2 +- 1.2 (mT5 encoder), 85.9 +- 1.3 (XLM-R), and 64.7, 64.0, 73.2 zero-shot from en-US? (H15 fact 6)
  - Day-one verification: Not in this corpus: E-03 shows v2 (17 June 2022); Table 8 is in the paper body, whose PDF the keyless transport refuses and whose HTML rendering holds the introduction's en-US test utterance. Day-one step: open https://arxiv.org/pdf/2204.08582v2 and read Table 8, row he-IL

## Decision

- Hold, cited: H15 facts 7 (U-7: the sixteen MASSIVE authors in order, the title, v2 of 17 June 2022; SLURP's four
  authors, title and EMNLP 2020), 8 (U-8: for any purpose, even commercially, with attribution) and 9 (U-9: macro is
  the unweighted mean over the labels given, a predicted-only label is left out, a gold label with no true positive
  scores 0).
- Half established: fact 4 (U-4), in substance from the repository's own notice; "includes some of SLURP's text" and
  the archive LICENSE's wording rest on the archive alone.
- Not established in this corpus: facts 1, 2, 3, 5 and 6 (U-1, U-2, U-3, U-5, U-6). Each owner's page is binary, too
  large for the keyless transport, refused, absent from the repository, or holds dataset text (the README's example
  records, the paper's introduction). The day-one steps under Known unknowns settle them; those for U-1, U-3, U-4 and
  U-5 download the 40 MB archive, and none prints dataset text.
- Out of scope: the CC BY 4.0 legal code, and whether a router's support set is material adapted from MASSIVE
  (HEBREW_ROUTER.md marks that inferred, not legal advice).

## Next steps

1. Review the **TODO** sections above (Contradictions, Decision) before handing off.
2. Hand this file to the builder (phase 2). Re-running `node "/home/user/Fetchproof/fetchproof/bin/brief.mjs"`
   redrafts this file while it is unedited; after any edit it refuses without `--force`,
   so your judgements are preserved.

<!-- fetchproof:brief-draft body=4a3538744c62c1e0 inputs=5b902299f0a70e80 gate=pass -->
