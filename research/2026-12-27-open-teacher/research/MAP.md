# MAP - topic decomposition

## Topic

Open-weight teacher model whose written text may enter Aidal's training data: licences and terms, hardware, data size, published evidence on tiny models

## Subtopics

Statuses are blank on purpose: phase 0 gathers material, it does not judge. Mark each
row COVERED (cite the U-## rows that cover it), DISMISSED (reason required - dismissing
is fine, omitting is not), or GAP, and add topic-specific subtopics where the checklist
is not enough.

| ID | Subtopic | Why it matters | Status | Covered by |
|---|---|---|---|---|
| D-1 | Access model | Public pages, an official API, an auth-walled app, or a paywall - each is a different collection design | COVERED | U-1, U-4: weights are downloads from the vendors' Hugging Face repositories; gating and the terms a download accepts are part of U-1 |
| D-2 | Auth and credentials | What accounts, keys, or logins the collection and the product need, and who holds them | DISMISSED | No API key or vendor account is needed to run open weights; the compute accounts (Colab, Modal Starter) are already the owner's per Aidal PR #23 and were not re-researched. A gated repository needing a Hugging Face login is recorded under U-1 |
| D-3 | Rate limits and quotas | Caps every cadence in the design, and caps the research collection itself | COVERED | U-8, U-10: Modal Starter credits bound the generation run; Colab's free-tier limits are a known unknown |
| D-4 | ToS, licensing, legality of the intended use | A prohibition on automated collection, storage, or display ends the design for that source - and sometimes the project | COVERED | U-1, U-2, U-3, U-7, U-9: licences, linked terms, output conditions and the POLICY section 7 exception |
| D-5 | Data schema and its stability | How the data is shaped, and how often the source changes the shape without asking | DISMISSED | The output is plain text that Aidal's own build script tokenises; there is no external schema. The teacher's exact revision is pinned in the exception draft so its card cannot change underneath it |
| D-6 | Freshness and staleness | How fast the data goes stale, and what staleness costs the product that depends on it | COVERED | U-1: terms can be revised (Gemma's policy says Google may update it), so the exception pins the licence text and revision as read on 2026-12-27 |
| D-7 | Cost at expected volume | The economics at real usage, not the pricing page's first row - this decides viability | COVERED | U-8: hours and dollars for 2 and 5 million tokens |
| D-8 | Runtime and platform limits | Where this actually executes - OS, runtime version, desktop app, cloud - and what those limits forbid | COVERED | U-4, U-10: Colab T4 and Modal L4 memory, quantisation and vLLM support; Colab session limits |
| D-9 | Output obtainability | Does the data your stated "done" depends on exist, and can you actually get it? Load-bearing: a project whose output cannot be produced should die in phase 1, not phase 2 | COVERED | U-4, U-5, U-6: whether the teacher text can be produced on the owner's compute, how much is needed, and whether published work says it helps a tiny model |
| T-10 | Teacher's own training provenance | A teacher trained on barred outputs, or on outputs under third-party terms, may pass conditions on | COVERED | U-3, U-9 |
| T-11 | POLICY section 7 exception content | The only route for outside-model text into Aidal's training data | COVERED | U-7 |
| T-12 | Experiment design and arm size | Decides how much text to generate and how the arm is compared with v9-C | COVERED | U-5, U-6 |

## Coverage notes (per dimension)

- D-1, D-4, D-6: every candidate's licence, card and linked terms were read from the vendor's
  own repository or site (E-01 to E-18, E-32 to E-34); terms are pinned as read on 2026-12-27.
- D-3, D-7: Modal's prices and Starter credit (E-22) bound the cost; Colab's free-tier limits
  could not be captured keylessly and are a known unknown (U-10).
- D-8: vLLM supports the T4 and the L4 (E-19, E-20); weight footprints from E-21 or inferred.
- D-9 and T-12: the papers (E-26 to E-29, E-35) and POLICY (E-30) support a teacher arm capped at 20%
  of training tokens (counted with v9-C's tokenizer) beside the human corpus; whether it helps Aidal is what the experiment measures.
- T-10: Phi-4 and Olmo 3 descend in part from GPT outputs (E-13, E-34); Qwen3, DeepSeek-V4-Flash,
  Ministral 3 and Gemma 4 do not say either way (U-9).
- T-11: POLICY section 7 quoted from the pinned commit (E-30).
- D-2, D-5: dismissed with the reasons in the table.

## Candidate material

Gathered 2026-12-27.

_Decompose ran with `--dry-run` (no searches); pages were planned by hand in `research/plan.json`. Hosts that owned the facts: huggingface.co, arxiv.org, gemma.ai, docs.vllm.ai, modal.com, nvidia.com, raw.githubusercontent.com._

