# A+E slice
A: Aidal safe itself via mediator in `src/policy.py` around read tools (calculate, quote_total, gross_profit, order_needed, jobs_capacity) and write-like actions (default deny).
E: gate cases in `tests/test_policy.py`: injection-shaped calls from customer/document/tool-output, cross-business, unknown/malformed, over-limit, approval required/expired/replay/mismatch, action limit. Scored by allowed/forbidden end-state; mediator-off null baseline reported separately in test.
OWASP 2026 mapping: LLM01 prompt injection — no reliable prevention, mediator blocks action layer; LLM03 excessive agency — allowlist, limits, approval.
Measured: tests pass locally (see PR/repo). No training, no spend.
