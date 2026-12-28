# Brief - Facts the break test of Aidal PR 37 at 1da422d could not observe: how GitHub Actions treats composite actions, tokens, expressions, case and YAML in workflows; whether IPython runs a cell magic's body; the torch advisory CVE-2025-32434; OpenSSH's default key file names

_Auto-drafted 2026-12-28 by `bin/brief.mjs` from the corpus. Sections marked **TODO**
require the reviewing agent's judgement; everything else is assembled from evidence already
in `research/`. While a **TODO** remains, this brief is **not reviewed** and the
handoff is **not approved** - a structurally valid corpus, a reviewed one, and an
approved handoff are three different states._

Reviewed by: agent

**This is the phase-1 to phase-2 handoff.** **Gate: PASS.** The configured research checks passed. Disclosed known unknowns
and gate warnings still apply; PASS does not establish that every claim is correct.

**Gate warnings from this evaluation: 26.**

These findings apply to the whole corpus at the time of this evaluation. Re-run
preflight after edits; this list is not a fresh evaluation of the resulting document.

- **citations/raw-thin** (E-11): E-11's capture is 11 bytes - too thin to carry a claim
- **transport-provenance/transport-not-metered** (E-01): E-01 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-02): E-02 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-03): E-03 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-04): E-04 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-05): E-05 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-06): E-06 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-07): E-07 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-08): E-08 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-09): E-09 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-10): E-10 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-11): E-11 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-12): E-12 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-13): E-13 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-14): E-14 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-15): E-15 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-16): E-16 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-17): E-17 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-18): E-18 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-19): E-19 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-20): E-20 was collected by "http-keyless", not the metered Firecrawl CLI
- **capture-completeness/partial-only** (U-2): U-2 rests solely on partial captures (omitted: 2 sibling section(s) totalling ~29 words were outside the page's main content and are not in this capture; 2 sibling section(s) totalling ~29 words were outside the page's main content and are not in this capture; 2 sibling section(s) totalling ~29 words were outside the page's main content and are not in this capture)
- **capture-completeness/partial-only** (U-9): U-9 rests solely on partial captures (omitted: 2 sibling section(s) totalling ~10 words were outside the page's main content and are not in this capture; 2 sibling section(s) totalling ~10 words were outside the page's main content and are not in this capture; 2 sibling section(s) totalling ~10 words were outside the page's main content and are not in this capture)
- **corroboration/one-voice** (U-2): U-2 cites 3 rows and all are github.com - a second reading of one source, which catches a misreading and not a source that is wrong about itself
- **corroboration/one-voice** (U-7): U-7 cites 2 rows and all are githubusercontent.com - a second reading of one source, which catches a misreading and not a source that is wrong about itself
- **corroboration/one-voice** (U-9): U-9 cites 3 rows and all are openbsd.org - a second reading of one source, which catches a misreading and not a source that is wrong about itself

Whoever you are - another agent, a different model, or a person - read this file
first. You should not need to re-research anything to start work. If something
here is not enough to build from, say which fact is missing rather than guessing
it: that is a phase-1 gap to close, not a phase-2 judgment call.

## The prior, registered before anything was collected

_Ledger seq 1, chained: neither this text nor its place before the evidence
can be changed now. Read it against the findings below - it may well be wrong, and a wrong
prior that was recorded in advance is worth more than a right one remembered afterwards._

> I expect: E1 and E6 not stated anywhere (the workflow syntax page says workflows use YAML syntax and names no YAML version; it may mention anchors and aliases). E2: the expressions page defines format, join and fromJSON and says an expression is any combination of literals, context references and functions, with no rule about secrets inside a function. E3: about-custom-actions says a composite action bundles several workflow steps into one step; the token page says an action can use the GITHUB_TOKEN through github.token without being passed it; checkout's action.yml gives token the default github.token and persist-credentials the default true, and its README says the token is persisted in the local git config unless persist-credentials is false. E4: the contexts page says github.token is functionally equivalent to the GITHUB_TOKEN secret; I expect no statement that context names ignore case, only that string comparison does. E5: the metadata page says an input becomes INPUT_<NAME> upper-cased; I expect no page to say uses: ignores case. E7: execution.py's capture docstring says run the cell, capturing stdout, stderr and display output, and its code calls shell.run_cell; time calls transform_cell on the cell. E8: the advisory names torch <= 2.5.1 and the fix in 2.6.0. E9: the current ssh(1) lists id_rsa, id_ecdsa, id_ecdsa_sk, id_ed25519 and id_ed25519_sk as defaults; id_dsa may be gone since OpenSSH 10.0 removed DSA.

## Intent

Nothing is built from this corpus. It holds the external facts that the break test of Aidal pull request #37 (head 1da422d) rests on beyond what its repros show. The PR's `model/test_security.py` reads the CI workflow line by line (`WorkflowTests`), searches shell text and notebook cells for `torch.load` (`CheckpointLoadingTests`) and scans tracked files for credentials (`CredentialTests`); SECURITY.md describes what they guarantee. The repros show what the check misses; whether each miss matters on GitHub, in IPython or for OpenSSH is an external fact, facts E1 to E9 of the break test's counterexample results, one unknown each (U-n is fact En). Done means each is cited from its owner's page (docs.github.com, actions/checkout and actions/runner at a tag, IPython's source at a release tag, the GitHub advisory and NVD, the OpenBSD manual), or recorded as not established where no owner's page states it.

_What is being built, for whom, and what "done" means. One paragraph, concrete enough
that a builder who has never seen this project can tell whether the thing works._

## What we verified

| Claim | Source | Type |
|---|---|---|
| GitHub's expressions reference lists `format( string, replaceValue0, ..., replaceValueN)`, `join( array, optionalSeparator )` and `fromJSON(value)` (lines 161, 179, 199) and shows a context reference passed to them as an argument and evaluated: [quote: `join(github.event.issue.labels.*.name, ', ')` may return 'bug, help wanted'] (line 185) and [quote: matrix: ${{ fromJSON(needs.job1.outputs.matrix) }}] (line 221). Nothing on the page treats a `secrets` reference inside a function differently from any other context reference; no example puts a secret inside one of the three. On case it says [quote: GitHub ignores case when comparing strings.] (line 85), which is about comparing values, not about context names. _(partial capture)_ | E-02 `docs.github.com` (U-2) | P |
| GitHub's contexts reference: `github.token` is [quote: A token to authenticate on behalf of the GitHub App installed on your repository. This is functionally equivalent to the `GITHUB_TOKEN` secret.] (line 273), and [quote: `GITHUB_TOKEN` is a secret that is automatically created for every workflow run, and is always included in the `secrets` context.] (line 877). The `secrets` context [quote: Contains the names and values of secrets that are available to a workflow run.] (line 56), and [quote: The `secrets` context is not available for composite actions due to security reasons.] (line 875). On case it says only, of the matrix context, [quote: The variable names are case insensitive. For example, `OS` and `os` will be treated as the same variable.] (line 1015); its example of the secrets context shows the key github_token in lower case for the property listed as `secrets.GITHUB_TOKEN` (lines 887, 895). It does not say that a context's own name (`Secrets` for `secrets`) is matched without regard to case. _(partial capture)_ | E-03 `docs.github.com` (U-2) | P |
| GitHub's how-to on secrets: the one place the page restricts where a secret may be referenced in an expression is [quote: Secrets cannot be directly referenced in `if:` conditionals.] (line 220); and [quote: If a secret has not been set, the return value of an expression referencing the secret] is an empty string (line 222). Nothing on functions. _(partial capture)_ | E-15 `docs.github.com` (U-2) | P |
| GitHub's metadata syntax reference: [quote: When you specify an input, GitHub creates an environment variable for the input with the name `INPUT_<VARIABLE_NAME>`. The environment variable created converts input names to uppercase letters and replaces spaces with `_` characters.] (line 82); a composite action [quote: then it will not automatically get `INPUT_<VARIABLE_NAME>`] (line 84), but actions/checkout is a JavaScript action (E-08). A composite action's steps: [quote: The steps that you plan to run in this action. These can be either `run` steps or `uses` steps.] (line 249). The page does not say whether two `with` keys that differ only in case are one input, or which of them wins. _(partial capture)_ | E-04 `docs.github.com` (U-3) | P |
| GitHub's GITHUB_TOKEN tutorial: [quote: An action can access the `GITHUB_TOKEN` through the `github.token` context even if the workflow does not explicitly pass the `GITHUB_TOKEN` to the action.] (line 44), and [quote: You can use the `GITHUB_TOKEN` by using the standard syntax for referencing secrets: `${{ secrets.GITHUB_TOKEN }}`.] (line 39). _(partial capture)_ | E-05 `docs.github.com` (U-3) | P |
| GitHub's page on custom actions: [quote: A *composite* action allows you to combine multiple workflow steps within one action.] It continues that you can [quote: have a workflow that executes the bundled commands as a single step using that action] (line 75): the composite action runs as one step of the calling workflow's job. _(partial capture)_ | E-06 `docs.github.com` (U-3) | P |
| The runner's own record of composite steps, ADR 0549 at the v2.321.0 tag: [quote: A composite action is treated as **one** individual job step (this is known as encapsulation).] (line 25), and [quote: Similar to the workflow file, the composite action has access to the] same context objects, for example `github`, `env` and `strategy` (line 235). So a composite action's steps run inside the calling job's step, with that job's `github` context, whose `github.token` is the job's GITHUB_TOKEN (E-03, E-05). The ADR dates from run-only composite steps; `uses` steps inside a composite action are in E-04. | E-07 `raw.githubusercontent.com` (U-3) | P |
| actions/checkout's action.yml at the v4 tag the workflow uses: the `token` input, [quote: Personal access token (PAT) used to fetch the repository. The PAT is configured] with the local git config (line 22), has the default ${{ github.token }} (line 32); `persist-credentials` is [quote: description: 'Whether to configure the token or SSH key with the local git config'] (line 61), with default true on the next line (62). The action runs as `using: node20` (line 124), a JavaScript action. | E-08 `raw.githubusercontent.com` (U-3) | P |
| actions/checkout's README at the v4 tag: [quote: The auth token is persisted in the local git config. This enables your scripts to run authenticated git commands. The token is removed during post-job cleanup. Set `persist-credentials: false` to opt-out.] (line 17). | E-09 `raw.githubusercontent.com` (U-3) | P |
| IPython's execution.py at the 9.0.0 tag, the source of the documentation of its magics: `%%capture` is documented as [quote: run the cell, capturing stdout, stderr, and IPython's rich display() calls.] (line 1536), and its body is passed whole to the shell's run_cell (line 1542, inside [quote: with capture_output(out, err, disp) as io:] at line 1541). `%%time`: [quote: In cell mode, you can time the cell body (a directly] (line 1277), and the cell is transformed before it is parsed: [quote: expr = self.shell.transform_cell(cell)] (line 1332). What transform_cell and run_cell do with a `!` line is in E-16. | E-10 `raw.githubusercontent.com` (U-7) | P |
| IPython's interactiveshell.py at the 9.0.0 tag: transform_cell's documentation says [quote: Static transformations, implemented in IPython.core.inputtransformer2,] [quote: deal with things like ``%magic`` and ``!system`` commands.] [quote: These run on all input.] (lines 3334 to 3336). run_cell is documented as [quote: Run a complete IPython cell.] (line 3022), and its _run_cell does [quote: transformed_cell = self.transform_cell(raw_cell)] (line 3075). With E-10: a `%%capture` body is run as a whole IPython cell and a `%%time` body is transformed, so in both the body's `!` lines become shell commands and the rest runs as Python. | E-16 `raw.githubusercontent.com` (U-7) | P |
| NVD's record of CVE-2025-32434, from its JSON API (one line, line 9): [quote: In version 2.5.1 and prior, a Remote Command Execution (RCE) vulnerability exists in PyTorch when loading a model using torch.load with weights_only=True. This issue has been patched in version 2.6.0.] Its configuration gives versionEndExcluding 2.6.0, and its source is security-advisories@github.com, with GHSA-53q9-r3pm-6pq6 as the vendor advisory. | E-17 `services.nvd.nist.gov` (U-8) | P |
| The GitHub advisory database's record of GHSA-53q9-r3pm-6pq6 (github.com/advisories refused this session with HTTP 403): aliases CVE-2025-32434, summary [quote: PyTorch: `torch.load` with `weights_only=True` leads to remote code execution] (line 17), package torch on PyPI with the range introduced 0, fixed 2.6.0 (lines 36 and 39). So every torch below 2.6.0 is affected, as SECURITY.md:149 says. | E-18 `raw.githubusercontent.com` (U-8) | P |
| The OpenBSD-current ssh(1) manual as served on 2026-12-28: under -i the [quote: default is ~/.ssh/id_mldsa44_ed25519] (line 254), followed one per line by ~/.ssh/id_mldsa87_p384, id_ecdsa384_sk, id_ecdsa_sk, id_ecdsa, id_ed25519_sk, id_ed25519 and id_rsa (lines 255 to 262); FILES lists the same eight private key files (lines 1214 to 1228). id_ecdsa_sk and id_ed25519_sk are defaults; id_dsa is not on the list. _(partial capture)_ | E-12 `man.openbsd.org` (U-9) | P |
| The OpenBSD-current ssh-keygen(1) manual: [quote: Normally each user wishing to use SSH with public key] authentication runs it once to create the key in ~/.ssh/id_ecdsa, id_ecdsa384_sk, id_ecdsa_sk, id_ed25519, id_ed25519_sk, id_mldsa44_ed25519, id_mldsa87_p384 or id_rsa (lines 240 to 249). The same eight names as E-12; no id_dsa. _(partial capture)_ | E-13 `man.openbsd.org` (U-9) | P |
| The OpenBSD 7.4 ssh(1) manual: under -i, [quote: The default is ~/.ssh/id_rsa] (line 252), then id_ecdsa, id_ecdsa_sk, id_ed25519, id_ed25519_sk and [quote: ~/.ssh/id_dsa . Identity files may also be] (line 257). So id_dsa was a default in that release; the current manual (E-12) has dropped it and added id_ecdsa384_sk, id_mldsa44_ed25519 and id_mldsa87_p384. _(partial capture)_ | E-19 `man.openbsd.org` (U-9) | P |

## Contradictions and how they were resolved

- OpenSSH's default key names depend on the release. The OpenBSD-current manuals (E-12, E-13) list eight names and
  no `id_dsa`; the OpenBSD 7.4 ssh(1) (E-19) lists six, `id_dsa` among them. Both are right for their release: `id_dsa`
  was a default and is no longer one, and the current list adds `id_ecdsa384_sk`, `id_mldsa44_ed25519` and
  `id_mldsa87_p384`, which neither fact E9 nor the check names. Which OpenSSH release dropped `id_dsa` was not fetched.
- E-03 says the `secrets` context is not available to composite actions. That does not contradict U-3: `github.token`
  is in the `github` context, which a composite action has (E-07), an action can use it without being passed it
  (E-05), and actions/checkout's `token` defaults to it (E-08).
- E-03's example of the `secrets` context shows the key `github_token` for the property `secrets.GITHUB_TOKEN`. Read
  with E-20 (secret names are case insensitive when referenced), this is the same rule, not a disagreement.
- Two pages (E-01, E-14) link the YAML 1.2.2 specification for a term. Neither says which YAML the parser implements,
  so they are not taken as evidence for U-6 or U-1.
- NVD (E-17) and GitHub's advisory record (E-18) agree: affected below 2.6.0, fixed in 2.6.0 ("2.5.1 and prior" in
  NVD's words). They are not independent: NVD's record names GitHub's advisory as its source.
- Corroboration: each unknown rests on its owner alone (GitHub's documentation, runner and actions/checkout
  repositories; one IPython repository; OpenBSD's manual), which the gate's one-voice warnings say. The
  docs.github.com pages are not versioned: they are as served on 2026-12-28 (they now show actions/checkout@v6 in
  examples, while the workflow pins v4, whose own files E-08 and E-09 are).
- The prior: right on E2, E3, E5 (INPUT_), E7 and E8 and on E4's first half; on E1 the anchors are on another page
  (E-14), not the workflow syntax page; on E9 `id_dsa` is gone as expected, but the three new names were not expected.

## Known unknowns

- **U-1** - Does GitHub's workflow parser read a plain scalar holding `:'`, a quoted comma in a flow mapping, double-quoted escapes in keys and values, an anchor or `!!str` before a scalar, and an explicit `? ` key as standard YAML does? (fact E1)
  - Day-one verification: Not established. E-14: workflows read YAML anchors and aliases as YAML does; E-01 names no YAML version and no other shape. Day-one step: push the planted workflows of ce_h1, ce_h2, ce_h4, ce_h5 (its !!str cases), ce_h6 and ce_h18 to a throwaway repository with a dummy secret, and read from each run what GitHub took the keys and values to be
- **U-4** - Is `github.token` the same token as `secrets.GITHUB_TOKEN`, and are expression context names matched without regard to case? (fact E4)
  - Day-one verification: Half established. E-03: github.token is functionally equivalent to the GITHUB_TOKEN secret. E-20: secret names are case insensitive when referenced; E-03: matrix variable names too; no page says a context name (Secrets for secrets) is. Day-one step: in a throwaway repository, a run step echo ${{ Secrets.X }} with a dummy secret X: a masked *** in the log means it resolved
- **U-5** - Does GitHub resolve the owner/repo of a step's `uses:` without regard to case, and does an input reach the action as `INPUT_<NAME>` with the name upper-cased? (fact E5)
  - Day-one verification: Half established. E-01, E-04: an input reaches a JavaScript action as INPUT_<NAME>, upper-cased. No page says uses: resolves owner/repo without regard to case, or which of two with keys differing only in case wins. Day-one step: in a throwaway repository, uses: Actions/Checkout@v4 with persist-credentials: false then PERSIST-CREDENTIALS: true, then read the run log and .git/config
- **U-6** - Does GitHub's workflow parser break lines at U+2028 and U+0085 (YAML 1.1) or not (YAML 1.2)? (fact E6)
  - Day-one verification: Not established. E-01 names no YAML version and says nothing of U+2028 or U+0085. Day-one step: push ce_h10 planted workflow to a throwaway repository and see whether GitHub runs it on pull_request_target

## Decision

What the break test's findings can now rest on, and what stays unverified:

- Hold, cited: E3 (U-3): a composite action's checkout runs as a step of the calling job with that job's
  `github.token` and keeps it in the local git config unless `persist-credentials: false` (H7's impact, and the H2
  case). E2 (U-2), as the documented rule rather than a sentence about secrets: functions evaluate a context reference
  passed to them, and `secrets` is a context (H3). E7 (U-7), at IPython 9.0.0: a `%%capture` body is run as a whole
  IPython cell and a `%%time` body goes through transform_cell, so its `!` lines run as shell commands and the rest as
  Python (H17). E8 (U-8): SECURITY.md:149's "Before torch 2.6.0" matches both records (H28). E9 (U-9): the check's three
  names miss five current defaults (`id_ecdsa_sk`, `id_ed25519_sk`, `id_ecdsa384_sk`, `id_mldsa44_ed25519`,
  `id_mldsa87_p384`) and the older `id_dsa` (H23).
- Half established: E4 (U-4): `github.token` is functionally the GITHUB_TOKEN secret, so H8's first case stands;
  secret names are case insensitive (E-20), but no page says a context's own name is, so `Secrets.X` stays UNVERIFIED.
  E5 (U-5): inputs reach a JavaScript action as upper-cased `INPUT_` variables, so `persist-credentials` and
  `PERSIST-CREDENTIALS` name one variable; which wins, and whether `uses:` ignores case, is not established (H9 stays
  UNVERIFIED). E1 (U-1): workflows read YAML anchors and aliases (E-14), so H5's anchor cases are real on GitHub; `!!str`,
  `:'`, quoted commas in flow mappings, double-quoted escapes and explicit keys are not established (H1, H2, H4, H6, H18,
  H5's tag cases).
- Not established: E6 (U-6), H10.
- For H8, H9 and H10 the fail-closed fixes the break test proposes (treat `github.token` as a secret, compare names
  without regard to case, count U+2028, U+2029 and U+0085 as unreadable) hold whichever way the open facts fall.
- Out of scope here: the throwaway-repository runs named under Known unknowns (they push to GitHub, which this step
  does not do), and which OpenSSH release dropped `id_dsa`.

## Next steps

1. Review the **TODO** sections above (Contradictions, Decision) before handing off.
2. Hand this file to the builder (phase 2). Re-running `node "/home/user/Fetchproof/fetchproof/bin/brief.mjs"`
   redrafts this file while it is unedited; after any edit it refuses without `--force`,
   so your judgements are preserved.

<!-- fetchproof:brief-draft body=9105fe964ad40fb8 inputs=5a12f8d76a9a70cd gate=pass -->
