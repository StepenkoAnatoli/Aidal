# Discovery Contract - Facts the break test of Aidal PR 37 at 6a9df8e could not observe: how GitHub Actions runs a shell: python step, whether the github context carries the token, case in workflow keys, reusable workflows in another repository and action paths; whether IPython's %time, %timeit and %prun run their statement as Python and how it joins a continued ! or % line; the OpenPGP and PuTTY private key headers

Started 2026-12-29. This file is the definition of "enough information to build".
`node "/home/user/Fetchproof/fetchproof/bin/preflight.mjs"` reads it and blocks the build until every unknown
below is either `CLOSED` with evidence or `KNOWN-UNKNOWN` with a verification step.

## Build intent

Nothing is built from this corpus. It holds the external facts that the break test of Aidal pull request #37 (head 6a9df8e) rests on beyond what its counterexample scripts show. The PR's `model/test_security.py` reads the CI workflow (`workflow_problems`, `ci_problems`), searches shell text and notebook cells for checkpoint loads (`loading_problems`, `notebook_cells`) and scans tracked files for credentials; SECURITY.md describes what they guarantee. The scripts show what the check misses (H2, H3, H5, H9, H14, H18, H20); whether each miss matters on GitHub Actions, in IPython or for a real key file is an external fact, one unknown each. Done means each is cited from its owner's page (docs.github.com, the actions/runner repository at a tag, IPython's documentation and its source at the 9.0.0 tag the check cites, the OpenPGP RFC on rfc-editor.org, the PuTTY manual), or recorded as not established where no owner's page states it.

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
| U-1 | Does GitHub Actions run a step's `run` text with Python when the step sets `shell: python` (workflow syntax, `jobs.<job_id>.steps[*].shell`)? (H2) | H2: a `shell: python` step's alias or loader-as-a-value is read by the check as shell text and gives no problem; a defect only if GitHub runs it as Python | CLOSED | E-01, E-02 |
| U-2 | Does the `github` context include the job's token (`github.token`), so that rendering the whole context (`toJSON(github)`) puts the token in the output, and what do GitHub's docs say about printing whole contexts? (H3) | H3: `toJSON(github)` and three other whole-context forms give no "uses a secret" | CLOSED | E-03, E-04 |
| U-3 | Do IPython's `%time`, `%timeit` and `%prun` line magics run their statement as Python in the user's namespace, and does `%%timeit -s` run its setup code? (H5; IPython's documentation of its built-in magics, at the version named) | H5: six magic forms give no problem, because the check reads `%` lines as shell text | CLOSED | E-09, E-10, E-11 |
| U-4 | Does IPython join a `!` or `%` line that ends in a backslash with the next line before running it? (H9) | H9: a cell whose `!` line ends in `\` and continues on the next line gives 0 problems | CLOSED | E-12, E-09, E-13 |
| U-5 | Does GitHub read workflow keys (`uses`, `permissions`), event names (`pull_request_target`) and permission levels without regard to case? (H18) | H18: `Uses:`, `USES:`, `Pull_Request_Target`, `PULL_REQUEST_TARGET` and `Permissions: contents: WRITE` give no problem; each is a false pass only if GitHub accepts that spelling | KNOWN-UNKNOWN | Not established: no page says. E-01, E-05: keys, event names and permission levels are spelled in lower case, and case insensitivity is stated only for concurrency group names, matrix variable names and INPUT_ variables; E-04: string comparison in expressions ignores case. E-08: the runner's step converter matches step keys with a C# string switch, but the service that parses workflow files is not public. Day-one step: in a throwaway repository push one workflow per spelling (Uses: in a step, Pull_Request_Target and PULL_REQUEST_TARGET under on:, Permissions: with contents: WRITE) and read whether GitHub reports an invalid workflow or runs it, and with which token permissions |
| U-6 | May a job call a reusable workflow in another repository (`uses: owner/repo/.github/workflows/file.yml@ref`), and whose code then runs? Does GitHub document a path form such as `actions/checkout/.@v4` (an action in a subdirectory of a repository: `{owner}/{repo}/{path}@{ref}`)? (H20) | H20: a remote reusable workflow and `actions/checkout/.@v4` without `with` give no problem, and threat 8 does not state that limit | KNOWN-UNKNOWN | Half established. E-06, E-07, E-01: a job may call a reusable workflow in another repository (public, or private with that repository's access set), and the other repository's workflow file at the named ref runs as the caller's jobs, with the caller's github context and github.token. E-01: the step form {owner}/{repo}/{path}@{ref} is documented; no page gives . as a path. E-08: the runner reads actions/checkout/.@v4 as repository actions/checkout with path . (what it then does with . was not fetched). Day-one step: in a throwaway repository, a step uses: actions/checkout/.@v4 with persist-credentials: false, then read the run log for which action ran and whether .git/config keeps an extraheader |
| U-7 | What is the armor header line of an OpenPGP private key block, and the first line of a PuTTY private key file (`.ppk`), in their owners' documents (the OpenPGP RFC; PuTTY's documentation)? (H14) | H14: the check's private key pattern finds PEM and OpenSSH keys but not a PGP private key block or a PuTTY key file | CLOSED | E-14, E-15, E-18, E-16 |

## Questions for the human (maximum 3)

Intent questions only - things no document can answer. Facts never go here; they go in
the table above. If a question's answer is in public documentation, it is a research
task, not a question.

## Already decided

Locked decisions for this project. Do not revisit these without the human.
