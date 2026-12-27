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
- To rebuild the corpus, run `node "$HOME/.agents/fetchproof/bin/research.mjs" --transport http-keyless` here. It fetches each planned page afresh.
- A page may have changed since 27 December 2026: compare the new capture's hash with the ledger's entry for that URL.
- At collection time, the gate passed with the pages present: `PASS  0 blocking, 38 warning(s), 17 passing`.
