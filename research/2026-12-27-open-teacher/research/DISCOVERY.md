# Discovery Contract - Open-weight teacher model whose written text may enter Aidal's training data: licences and terms, hardware, data size, published evidence on tiny models

Started 2026-12-27. This file is the definition of "enough information to build".
`node "$HOME/.agents/fetchproof/bin/preflight.mjs"` reads it and blocks the build until every unknown
below is either `CLOSED` with evidence or `KNOWN-UNKNOWN` with a verification step.

## Build intent

A decision record for Aidal's owner, not code. On 27 December 2026 the owner decided that
Aidal (a 12.6M-parameter TinyLM, 256-token context, English first, initialised at random and
trained by the owner) will learn from another model: text written by a teacher model enters
Aidal's training data, while Aidal's parameters still start from random weights. This project
names one open-weight teacher (and a runner-up) whose licence, model card and linked terms allow
commercial use and put no condition on a model trained on its outputs; says whether that teacher
can generate text on a free Colab T4 or a Modal L4, and roughly how many hours and dollars 2 and
5 million tokens cost; proposes how much teacher text the first experiment needs; summarises
what primary papers show about tiny models trained on teacher-written text; and lists what a
POLICY.md section 7 exception must contain. "Done" means the owner can approve or reject a named
teacher, an exception draft (marked as a proposal he has not approved) and a first experiment
(the v9-C control, at least 3 seeds, against one arm with teacher text, same tokenizer and token
budget, scored on bits per byte on held-out human text and on the business benchmark) without
further research. This is not legal advice: where a licence question needs a lawyer, the brief
says so.

## Unknowns

A fact belongs here when guessing it wrong changes the design: API limits and pricing,
auth model, data schemas, rate limits, licensing/ToS, platform behavior, current library
versions, competitor pricing, data availability.

Status is exactly one of:
- `CLOSED` - proven by an `E-##` row in `research/EVIDENCE.md` (which must point at cached raw text).
- `KNOWN-UNKNOWN` - unreachable now; the `Evidence` cell names the day-one verification step.

Anything else (`OPEN`, blank, "in progress") fails the gate.

Task items 1 to 7 of the owner's brief map to U-1 to U-7; U-8 (time and cost), U-9 (cards
silent on their own training data) and U-10 (Colab limits) split items 4 and 3.

| ID | Unknown | Why it blocks the build | Status | Evidence |
|---|---|---|---|---|
| U-1 | Which open-weight candidates (Qwen3 up to 8B, DeepSeek-V4-Flash, AI2 OLMo latest, Mistral's Apache models, Microsoft Phi-4, Google Gemma) allow commercial use and put no condition on a model trained on their outputs, per model card, LICENSE and linked terms; and the Llama licence clause that excludes Llama under POLICY section 3 | A teacher whose terms condition a model trained on its outputs (naming, derivative status, use policy) fails POLICY section 3 and ends the candidate | CLOSED | E-01, E-02, E-03 (Qwen3: Apache-2.0, no output clause); E-04, E-05 (DeepSeek-V4-Flash: MIT); E-06, E-07, E-08 (Olmo: Apache-2.0 plus Ai2 use guidelines); E-09 (Ministral 3: Apache-2.0); E-10, E-11, E-12 (Phi-4: MIT); E-14, E-15, E-16, E-17, E-32 (Gemma 1 to 3n: Model Derivative clause; Gemma 4: Apache-2.0); E-18 (Llama 3.1 clause 1.b.i) |
| U-2 | What each candidate's card or terms say about ownership or use of outputs, attribution, and notices | Decides what the exception must record and what ships beside Aidal | CLOSED | E-14 (Google claims no rights in Gemma outputs); E-02, E-05, E-11 (Apache and MIT notice conditions only, none on outputs); E-08 (Ai2 disclosure rule); E-18 (Llama naming); E-01, E-04, E-09 (cards silent on outputs) |
| U-3 | Whether any candidate's card or report says it was trained on outputs of Claude, GPT or Gemini (or on another model's outputs under extra terms) | Text from a teacher that learned from barred outputs may carry those vendors' or third parties' conditions | CLOSED | E-13 (Phi-4 learned from GPT-4 and GPT-4o output); E-34 (Olmo 3 Instruct SFT includes GPT-4.1 responses); E-03 (Qwen3 names only Qwen models as data writers); E-16, E-33 (Gemma 4 card and report name no outside model) |
| U-4 | Whether each candidate runs for generation on a free Colab T4 (15 GB) or a Modal L4: memory per size and quantisation, and vLLM support for T4 and L4 | A teacher that cannot run on the owner's compute is not usable | CLOSED | E-19, E-20 (vLLM supports T4 SM 7.5 and L4 SM 8.9; FP8 W8A8 not on Turing); E-21 (Qwen3 memory by quantisation); E-25, E-31 (L4 24 GB, 300 GB/s; T4 16 GB); E-01, E-04, E-09, E-10, E-12, E-16 (sizes) |
| U-5 | How much teacher text the first experiment needs, given v9-C's 20-million-token soft floor, and what arm size to propose | Sets the generation budget and the experiment design | CLOSED | E-30 (20M soft floor); E-29 (up to 4 epochs of repetition is nearly free); E-35 (keep human data), E-28 (keep the original data, itself GPT-written; accumulate, do not replace); E-26. Proposal (inferred) in the brief: teacher text capped at 20% of the arm's training tokens counted with v9-C's tokenizer (about 5M Qwen tokens generated, then trimmed), beside the v9-C corpus, same token budget, 2M Qwen tokens as a first pilot |
| U-6 | What primary papers show about tiny models (under about 100M parameters) trained from scratch on teacher-written text: TinyStories, phi-1, model collapse (Shumailov et al., Nature 2024) and what mixing real data does | Decides whether a teacher arm is worth running and how to mix it | CLOSED | E-26 (TinyStories, under 10M params, GPT-written stories); E-27 (phi-1, 350M and 1.3B, 6B human plus 1B synthetic); E-35 (Shumailov preprint: 10% original data keeps degradation minor); E-28 (9M to 125M models: accumulating real data avoids collapse) |
| U-7 | What a POLICY.md section 7 exception must contain | The exception is the only route for outside-model text into training | CLOSED | E-30 (POLICY section 7 quoted: what it covers, why, licence and technical consequences, effect on independence and distribution, owner approval; a change to what Aidal is needs the founding rule revised) |
| U-8 | Hours and cost to generate 2 and 5 million tokens on a Colab T4 and a Modal L4 (inferred estimate, arithmetic shown), and the free-tier limits that bound it | Decides whether the arm fits the $0 net spend and the Starter credits | CLOSED | E-22 (Modal L4 $0.000206/s, T4 $0.000150/s, CPU and memory billed, $30/month Starter); E-25 (L4 300 GB/s, 121 dense FP16 TFLOPS); E-21 (memory). Estimate is inferred, arithmetic in the brief |
| U-9 | For candidates whose card is silent on their own training data, whether they were trained on Claude, GPT or Gemini outputs | Residual provenance risk the exception must name | KNOWN-UNKNOWN | Cards and reports collected say nothing either way for Qwen3 beyond Qwen models (E-01, E-03), DeepSeek-V4-Flash (E-04), Ministral 3 (E-09) and Gemma 4 (E-16, E-33). Day-one verification: read the Ministral 3 paper (arXiv 2601.08584) and the Gemma 3 report (arXiv 2503.19786) sections on distillation and post-training data, and ask the chosen teacher's vendor in writing whether any Claude, GPT or Gemini output was used; record the answer in the exception |
| U-10 | Colab free-tier limits for a generation run (session length, GPU availability) and the T4's memory bandwidth | Bounds the hours a free T4 can give and the T4 throughput estimate | KNOWN-UNKNOWN | The keyless captures of the Colab FAQ (E-23) and NVIDIA's T4 page (E-24) are partial and miss both facts; the FAQ's source HTML beside E-23 holds a usage-limits answer the checked capture lacks. Day-one verification: open https://research.google.com/colaboratory/faq.html in a browser and read "What are the usage limits of Colab?", and read the T4 bandwidth from NVIDIA's T4 datasheet; then time a 10-minute vLLM run on a free T4 and record tokens per second before planning hours |

## Questions for the human (maximum 3)

Intent questions only - things no document can answer. Facts never go here; they go in
the table above. If a question's answer is in public documentation, it is a research
task, not a question.

None were asked during research; the defaults taken are listed in the brief. Two remain for
the owner when he reviews the exception draft:
1. Does shipping an Apache-2.0 or MIT licence notice and an attribution line beside Aidal count
   as "a condition incompatible with distributing Aidal under its own name" (POLICY section 3)?
   The default taken: no, a notice is not a naming condition. A lawyer should confirm.
2. Which human-written, approved text should seed the teacher's prompts? Default: only sources
   already `approved` in `model/datasets.lock.json`, never benchmark items.

## Already decided

Locked decisions for this project. Do not revisit these without the human.

- 27 December 2026 (owner): Aidal will learn from another model's written text; its parameters
  still start from random weights (POLICY section 1 is unchanged).
- Claude, GPT and Gemini outputs are ruled out: their providers' usage policies bar training
  (or generating data for) competing models. Not re-researched here.
- POLICY.md section 2 bars every outside model's output unless a written section 7 exception
  exists; section 3 bars any source with a condition incompatible with distributing Aidal under
  its own name; section 4 records the Llama- and Qwen-written text in v2 to v7-C.
- Compute: Colab free GPUs and Modal Starter credits (Aidal PR #23); Kaggle is excluded for
  commercial development.
- No model weights are downloaded, no model is run and no data is generated in this project.
