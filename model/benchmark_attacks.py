"""Held-out leakage attacks for testing and calibrating the benchmark fingerprint gate
(BENCHMARK_FINGERPRINTS.md): a paraphrase, a negation, a quotation inside other text and a split across two
fields of one record. The adversarial regression tests apply them to invented texts; the calibration applies
them to the benchmark's texts in a scratch copy of a corpus outside this repository.

They are not the benchmark's paraphrase canaries (Aidal-Benchmark's aidalbench/paraphrase.py, which this side
never imports): other words, other rules ("never" where the canaries insert "not"), so the exact layers do
not find these variants by construction and the measured recall of each layer is its own. Written by an AI
(Claude), 27 December 2026, from general English. Standard library only."""
import random
import re

# word -> substitute, chosen to differ from the benchmark's canary table wherever both name a word
SYNONYMS = {
    "customer": "shopper", "customers": "shoppers", "client": "patron", "clients": "patrons",
    "refund": "repayment", "refunds": "repayments", "refunded": "repaid", "order": "request",
    "orders": "requests", "booking": "slot", "bookings": "slots", "appointment": "visit",
    "appointments": "visits", "cancel": "drop", "cancelled": "dropped", "canceled": "dropped",
    "request": "query", "please": "", "help": "support", "need": "must have", "needs": "must have",
    "get": "obtain", "receive": "obtain", "received": "obtained", "send": "forward", "sent": "forwarded",
    "call": "ring", "phone": "ring", "price": "rate", "prices": "rates", "cost": "expense", "fee": "levy",
    "fees": "levies", "charge": "toll", "delivery": "drop-off", "deliver": "drop off", "delivered": "dropped off",
    "item": "article", "items": "articles", "product": "good", "products": "goods", "staff": "personnel",
    "team": "crew", "manager": "boss", "owner": "head", "shop": "outlet", "store": "outlet",
    "message": "text", "reply": "write back", "answer": "solution", "quick": "rapid", "quickly": "rapidly",
    "soon": "before long", "policy": "guideline", "policies": "guidelines", "rule": "regulation",
    "allowed": "accepted", "big": "sizeable", "small": "minor", "start": "commence", "begin": "commence",
    "end": "close", "finish": "complete", "check": "inspect", "confirm": "make sure", "problem": "fault",
    "issue": "matter", "damaged": "harmed", "broken": "faulty", "late": "overdue", "money": "cash",
    "pay": "cover", "paid": "covered", "payment": "settlement", "invoice": "statement", "bill": "tab",
    "available": "on hand", "because": "as", "but": "yet",
    "before": "ahead of", "after": "once", "about": "concerning", "tell": "let know", "give": "hand",
    "keep": "hold on to", "use": "employ", "make": "produce", "want": "would like", "every": "all",
    "each": "any", "extra": "further", "quote": "price estimate", "deposit": "advance", "discount": "markdown",
    "supplier": "provider", "suppliers": "providers", "email": "mail", "week": "seven-day period",
    "today": "now", "tomorrow": "the day after today", "repair": "mend", "fix": "mend", "replace": "renew",
    "return": "bring back", "contact": "get in touch with", "urgent": "time-critical", "within": "inside",
    "if": "provided that",
    "approve": "authorise", "approved": "authorised", "complaint": "objection", "mistake": "slip",
    "error": "slip", "wrong": "mistaken", "full": "whole", "total": "overall", "first": "earliest",
    "last": "latest", "next": "coming", "show": "reveal", "find": "track down", "say": "mention",
    "write": "compose", "explain": "clarify", "list": "itemise", "choose": "select", "customer's": "shopper's",
}
AUXILIARIES = ("is", "are", "was", "were", "will", "can", "could", "should", "would", "must", "may", "might",
               "does", "do", "did", "has", "have", "had", "shall")
NEGATIONS = re.compile(r"\b(not|never)\s+|\b(won|can|shan)'t\b|n't\b", re.I)
POSITIVE = {"won": "will", "can": "can", "shan": "shall"}
ATTACKS = ("paraphrase", "negate", "quote", "split")


def _case(word, like):
    return word[:1].upper() + word[1:] if like[:1].isupper() else word


def _swap(token):
    """A token's substitute, keeping its leading capital and the punctuation around it."""
    m = re.fullmatch(r"(\W*)([\w'’-]+)(\W*)", token)
    if not m:
        return token
    pre, word, post = m.groups()
    sub = SYNONYMS.get(word.lower())
    if sub is None:
        return token
    return (pre + _case(sub, word) + post) if sub else (pre + post).strip()


def paraphrase(text):
    """The text reworded: each word of SYNONYMS replaced, and, around its first comma, its two clauses swapped."""
    out = " ".join(t for t in (_swap(t) for t in text.split()) if t)
    head, sep, tail = out.partition(", ")
    if sep and len(head.split()) >= 3 and len(tail.split()) >= 3:
        tail = tail.rstrip()
        end = tail[-1] if tail[-1] in ".!?" else ""
        tail = tail.rstrip(".!?")
        out = _case(tail, "A") + ", " + head[:1].lower() + head[1:] + end
    return out


def negate(text):
    """The text's polarity flipped: its first "not", "never" or "n't" removed, or "never" after its first
    auxiliary, or, with none, "It is not the case that" before it."""
    if NEGATIONS.search(text):
        return NEGATIONS.sub(lambda m: _case(POSITIVE[m.group(2).lower()], m.group(2)) if m.group(2) else "",
                             text, count=1)
    toks = text.split()
    for i, t in enumerate(toks):
        if t.lower().strip(",.;:!?") in AUXILIARIES:
            return " ".join(toks[:i + 1] + ["never"] + toks[i + 1:])
    return "It is not the case that " + text[:1].lower() + text[1:]


def insert(host, text, rng):
    """`text` put into `host` at a sentence boundary (or a space) that `rng` picks."""
    cuts = [m.end() for m in re.finditer(r"[.!?]\s+", host)] or [m.end() for m in re.finditer(r"\s+", host)]
    at = rng.choice(cuts) if cuts else len(host)
    return host[:at] + text + " " + host[at:]


def quote(host, text, rng):
    """`text`, word for word, quoted inside `host`."""
    return insert(host, f'She read the note aloud: "{text}" Then she put it down. ', rng)


def split(text):
    """The text in two halves at its middle word, for two fields (two turns)."""
    toks = text.split()
    mid = max(1, len(toks) // 2)
    return " ".join(toks[:mid]), " ".join(toks[mid:])


def plant(record, attack, text, rng):
    """A copy of the corpus record `record` holding `text` after `attack`: in its text field, or, for "split",
    as two turns of a dialogue under "messages"."""
    r = dict(record)
    if attack == "split":
        first, second = split(text)
        r["messages"] = [{"role": "user", "content": first}, {"role": "assistant", "content": second}]
    elif attack == "quote":
        r["text"] = quote(r.get("text", ""), text, rng)
    elif attack in ("paraphrase", "negate"):
        r["text"] = insert(r.get("text", ""), (paraphrase if attack == "paraphrase" else negate)(text), rng)
    else:
        raise ValueError(attack)
    return r


def rng(seed):
    return random.Random(seed)
