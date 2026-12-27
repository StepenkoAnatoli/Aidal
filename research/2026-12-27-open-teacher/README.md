# Which open-weight model can Aidal learn from? (27 December 2026)

A Fetchproof research project for the owner's decision of 27 December 2026: Aidal itself learns from another model, through text a teacher model writes for its training data. **Start with [research/BRIEF.md](research/BRIEF.md).** It recommends a teacher and a first experiment, and holds a draft of the POLICY.md section 7 exception. The draft is **a proposal the owner has not approved**.

## What is here, and what is not
- Here:
  - the contract (`research/DISCOVERY.md`);
  - the map (`research/MAP.md`);
  - the evidence table, with the exact quotes each claim rests on (`research/EVIDENCE.md`);
  - the plan (`research/plan.json`);
  - the prior registered before collecting (`research/PRIOR.md`);
  - the hash-chained fetch ledger (`research/raw/.fetches.jsonl`);
  - the brief.
- **Not here: the saved copies of the 35 pages** (`research/raw/*.md` and `*.source.html`). They are other people's work: vendor terms, licences, model cards, papers. This repository is public, and most of those pages carry no licence to redistribute them. So they are left out by the owner's decision of 27 December 2026 (`.gitignore`).
- Each evidence row names its URL and quotes the sentence it rests on.

## Checking it without the pages
- Run from this folder. `handoff.mjs` and `preflight.mjs` report the pages as missing; that is expected here, not damage.
- To check a claim, open its URL and find the quoted sentence.
- To rebuild the corpus, run `node "$HOME/.agents/fetchproof/bin/research.mjs" --transport http-keyless` here **twice**: one run fetches at most 25 of the plan's 35 pages.
- **A rebuilt corpus does not pass the gate as the original did.** Two rebuilds in fresh clones on 27 December 2026, a few hours after collection, showed:
  - Some pages change their bytes from one fetch to the next, so `preflight.mjs` fails `body-unmodified` for them against the ledger. Three of the 35 did in the first rebuild (the Colab FAQ, Modal's pricing page and vLLM's quantisation docs), and five in the second (the same three, plus NVIDIA's L4 and T4 pages).
  - E-31 (Google Cloud's GPU page, first served in Indonesian) came back under its plan address as a new row, so E-31's own page stays missing.
  - Apart from E-31, no quoted sentence was reported missing from the new pages, in either rebuild.
- So check the claims by their quotes, not by the hashes. A different hash shows that a page's bytes changed, not that the quoted sentence did; `preflight.mjs` reports any quote it cannot find in the new page.
- At collection time, the gate passed with the pages present: `PASS  0 blocking, 38 warning(s), 17 passing`.
