# Discovery Contract - Facts the break test of Aidal PR 37 at 1da422d could not observe: how GitHub Actions treats composite actions, tokens, expressions, case and YAML in workflows; whether IPython runs a cell magic's body; the torch advisory CVE-2025-32434; OpenSSH's default key file names

Started 2026-12-28. This file is the definition of "enough information to build".
`node "/home/user/Fetchproof/fetchproof/bin/preflight.mjs"` reads it and blocks the build until every unknown
below is either `CLOSED` with evidence or `KNOWN-UNKNOWN` with a verification step.

## Build intent

Nothing is built from this corpus. It holds the external facts that the break test of Aidal pull request #37 (head 1da422d) rests on beyond what its repros show. The PR's `model/test_security.py` reads the CI workflow line by line (`WorkflowTests`), searches shell text and notebook cells for `torch.load` (`CheckpointLoadingTests`) and scans tracked files for credentials (`CredentialTests`); SECURITY.md describes what they guarantee. The repros show what the check misses; whether each miss matters on GitHub, in IPython or for OpenSSH is an external fact, facts E1 to E9 of the break test's counterexample results, one unknown each (U-n is fact En). Done means each is cited from its owner's page (docs.github.com, actions/checkout and actions/runner at a tag, IPython's source at a release tag, the GitHub advisory and NVD, the OpenBSD manual), or recorded as not established where no owner's page states it.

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
| U-1 | Does GitHub's workflow parser read a plain scalar holding `:'`, a quoted comma in a flow mapping, double-quoted escapes in keys and values, an anchor or `!!str` before a scalar, and an explicit `? ` key as standard YAML does? (fact E1) | H1, H2, H4, H5, H6, H18 are false passes only if GitHub reads these shapes as the YAML parsers here do | KNOWN-UNKNOWN | Not established. E-14: workflows read YAML anchors and aliases as YAML does; E-01 names no YAML version and no other shape. Day-one step: push the planted workflows of ce_h1, ce_h2, ce_h4, ce_h5 (its !!str cases), ce_h6 and ce_h18 to a throwaway repository with a dummy secret, and read from each run what GitHub took the keys and values to be |
| U-2 | Do `format()`, `join()` and `fromJSON()` in a `${{ }}` expression evaluate an argument that is a `secrets.X` context reference? (fact E2) | H3: whether `${{ format('{0}', secrets.HF_TOKEN) }}` puts the secret in a run step | CLOSED | E-02, E-03, E-15 |
| U-3 | Does a composite action's step run in the calling job with that job's `GITHUB_TOKEN`, and does actions/checkout (v4) keep the token in the local git config unless `persist-credentials` is false, its default being true? (fact E3) | H7 (and H2): the impact of a checkout inside a local composite action | CLOSED | E-04, E-05, E-06, E-07, E-08, E-09 |
| U-4 | Is `github.token` the same token as `secrets.GITHUB_TOKEN`, and are expression context names matched without regard to case? (fact E4) | H8: whether `github.token` and `Secrets.X` should count as secrets | KNOWN-UNKNOWN | Half established. E-03: github.token is functionally equivalent to the GITHUB_TOKEN secret. E-20: secret names are case insensitive when referenced; E-03: matrix variable names too; no page says a context name (Secrets for secrets) is. Day-one step: in a throwaway repository, a run step echo ${{ Secrets.X }} with a dummy secret X: a masked *** in the log means it resolved |
| U-5 | Does GitHub resolve the owner/repo of a step's `uses:` without regard to case, and does an input reach the action as `INPUT_<NAME>` with the name upper-cased? (fact E5) | H9: whether `Actions/Checkout@v4` is actions/checkout, and whether a second input differing only in case overrides the first | KNOWN-UNKNOWN | Half established. E-01, E-04: an input reaches a JavaScript action as INPUT_<NAME>, upper-cased. No page says uses: resolves owner/repo without regard to case, or which of two with keys differing only in case wins. Day-one step: in a throwaway repository, uses: Actions/Checkout@v4 with persist-credentials: false then PERSIST-CREDENTIALS: true, then read the run log and .git/config |
| U-6 | Does GitHub's workflow parser break lines at U+2028 and U+0085 (YAML 1.1) or not (YAML 1.2)? (fact E6) | H10: whether such a character hides a trigger from the check | KNOWN-UNKNOWN | Not established. E-01 names no YAML version and says nothing of U+2028 or U+0085. Day-one step: push ce_h10 planted workflow to a throwaway repository and see whether GitHub runs it on pull_request_target |
| U-7 | Does IPython run a `%%capture` or `%%time` cell's body through its input transforms, so that its `!` lines run as shell commands and the rest as Python? (fact E7) | H17: whether a `%%` cell dropped from the Python reading can load a checkpoint | CLOSED | E-10, E-16 |
| U-8 | Which torch versions does CVE-2025-32434 / GHSA-53q9-r3pm-6pq6 name for `torch.load` with `weights_only=True` running code, and which version fixes it? (fact E8) | H28: SECURITY.md:149 says "Before torch 2.6.0" | CLOSED | E-17, E-18 |
| U-9 | Which file names does OpenSSH use by default for a user's private keys, and are `id_dsa`, `id_ecdsa_sk` and `id_ed25519_sk` among them? (fact E9) | H23: SECURITY.md:167 says "SSH keys"; the scan knows fewer names | CLOSED | E-12, E-13, E-19 |

## Questions for the human (maximum 3)

Intent questions only - things no document can answer. Facts never go here; they go in
the table above. If a question's answer is in public documentation, it is a research
task, not a question.

## Already decided

Locked decisions for this project. Do not revisit these without the human.
