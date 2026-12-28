#!/usr/bin/env python3
"""Refuse a training corpus that holds Aidal-Benchmark's text (model/BENCHMARK_FINGERPRINTS.md).

Aidal-Benchmark is private: its final test must stay unseen, and this public repository may not hold its
text. It writes a fingerprint file instead (`python -m aidalbench fingerprints --out FILE`, format
aidal-benchmark-fingerprints/2): the SHA-256 of every run of 8 consecutive words of its texts and of its
canary; for a text under 8 words, of its whole text and of its runs of 4 words; and the same digests of the
benchmark's rule-based paraphrase canaries of its texts. This module reads that file and looks for the
digests in a corpus. The rules are implemented here on their own, not imported from Aidal-Benchmark, and
both sides test the same vectors.

policy_gate.py run-file calls it. A record holding an 8-word run, the canary or the whole text of a short
text of WHOLE_REFUSE words or more gets no run file; one holding a 4-word run of a short text, or the whole
text of a shorter one (WHOLE_REVIEW words or more), goes to the review queue the owner's approval covers.
Matches are reported by line number, ID hash and digest prefixes only, never by text. A record is read as
one sequence of words: its strings of two words or more, in order, so a text split across two fields is
found too. Exact digests only: a paraphrase that is not one of the canaries is not found here
(benchmark_semantic.py looks for those), so zero matches is not proof of absence. Standard library only.

  python3 model/benchmark_fingerprints.py --fingerprints FILE CORPUS.records.jsonl
"""
import hashlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORMAT = "aidal-benchmark-fingerprints/2"
# The exports the owner pins (GPT's review of 7c8041e, B1): a file is used only if its hash is here as approved, so
# one made from other text checks nothing and passes nothing. Each entry names the benchmark commit and command that
# made it, so anyone with the benchmark can make it again and compare the hash (the export is deterministic).
PIN_PATH = Path(__file__).resolve().parent / "benchmark-fingerprints.lock.json"
SPLITS = ("dev", "validation", "final-test")  # Aidal-Benchmark's splits
N = 8
SHORT_N = 4  # the run length of a text under N words
# A text under N words of WHOLE_REFUSE words or more, found whole in a record, refuses the corpus like an 8-word run;
# one of WHOLE_REVIEW to WHOLE_REFUSE - 1 words goes to the review queue; shorter ones (labels, names, numbers) are
# not looked for. Chosen by measurement on the clean corpora (BENCHMARK_FINGERPRINTS.md, "Short texts").
WHOLE_REFUSE = 4
WHOLE_REVIEW = 3
VECTOR_TEXT = "The Straße café’s ﬁle opens 10–12 on ＭＯＮＤＡＹ, £5 entry: שָׁלוֹם."
VECTOR_RUNS = (
    "04b49c960b7d3a9984c0f65cd251e8bb631ee9fa3009358f65aea692cfeb5010",
    "bbd2f60a0a6a167d4ce6582fc7a8a0bc9c3765e3af510e0115d7e90754f40263",
    "3b8c7e85beaadf0732be5d6a460039a6027fd40e9f7d8cd94233e0fda25c6203",
    "6e15bf9e39c7f6c59ee7d337a56194fa01a53c7fb9e44743892b957cd1a0b139",
    "28aa0dd3d5dc50a3bb9adaa671a0155ddd3a8de8264100278e33a1e8bb2281fd",
    "a2e7f0013cef7829f5df3ce315cb180e53a0588c7badbf837445dcd4cea97409",
)
# the short-text vector: its whole-text digest and its 4-word runs (docs/fingerprints.md in Aidal-Benchmark)
SHORT_VECTOR_TEXT = "Ｒefund the Straße café’s ﬁle!"
SHORT_VECTOR_WHOLE = "53e5a28522786b0d85fc94481d12a08e6176cf8dc8e64f814f908fe1ba0557dc"
SHORT_VECTOR_RUNS = (
    "4bfe42ae354fc4e9294d2d415113b5b3716e6189fca64c6b54a4b91ff535f4ee",
    "eb028a5857bf587508faa4d2d6c76cf1df012771c37672acfd24457b11223264",
    "b1f77ebd0c08c29f14285399d1e49490f35419c91ee6945bdc1aa2152eb769f7",
)
HEX = re.compile(r"[0-9a-f]{64}")
_SPLIT = None
_FOLDERS = None


def _split():
    """One pattern for every character outside the letter, mark and number categories: the format's
    per-character rule, built once, so a 170 MB corpus is not walked character by character in Python."""
    global _SPLIT
    if _SPLIT is None:
        ranges, start = [], None
        for c in range(sys.maxunicode + 2):
            drop = c <= sys.maxunicode and unicodedata.category(chr(c))[0] not in "LMN"
            if drop and start is None:
                start = c
            elif not drop and start is not None:
                ranges.append(f"{re.escape(chr(start))}-{re.escape(chr(c - 1))}")
                start = None
        _SPLIT = re.compile("[" + "".join(ranges) + "]+")
    return _SPLIT


def words(text):
    """NFKC, casefold, every character outside the letter, mark and number categories a space, split."""
    return _split().sub(" ", unicodedata.normalize("NFKC", str(text)).casefold()).split()


def _digest(ws):
    return hashlib.sha256(" ".join(ws).encode("utf-8")).hexdigest()


def runs(ws, n=N):
    """The digest of each run of n consecutive words, in order of position."""
    return [_digest(ws[i:i + n]) for i in range(len(ws) - n + 1)]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _repository_folders():
    """The (st_dev, st_ino) of this repository's folder and of every folder in it but .git's, read once: a folder
    is the repository's under any path that reaches it (break test of a714e75, H15: resolve() does not map a bind
    mount, or on macOS another letter case, back to this path)."""
    global _FOLDERS
    if _FOLDERS is None:
        found = set()
        for top, dirs, _ in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d != ".git"]
            st = os.stat(top)
            found.add((st.st_dev, st.st_ino))
        _FOLDERS = found
    return _FOLDERS


def require_private(path, what, must_exist=True):
    """`path`, resolved, if it may hold a private file of the benchmark's: outside this repository, which is
    public, by its path and by the identity (device and inode) of each folder on it that exists, outside any other
    git checkout, and with one hard link; or a stop naming `what`."""
    path = Path(path).resolve()
    inside = path == ROOT or ROOT in path.parents
    for p in (path, *path.parents):
        if inside:
            break
        try:
            st = p.stat()
        except OSError:
            continue  # not there yet
        inside = (st.st_dev, st.st_ino) in _repository_folders()
    if inside:
        raise SystemExit(f"Stop: {path} is inside the Aidal repository, which is public. Keep {what} outside it, "
                         "private like the benchmark items.")
    # Fable's review of dbc6821: resolve() sees neither a hard link to a file in this repository nor another
    # checkout of it, so the file must have one link and sit in no git work tree
    if any((p / ".git").exists() for p in path.parents):
        raise SystemExit(f"Stop: {path} is inside a git checkout. Keep {what} outside every repository, private like "
                         "the benchmark items.")
    try:
        links = path.stat().st_nlink
    except OSError:
        links = 1  # a missing file is refused where it is read
    if links > 1:
        raise SystemExit(f"Stop: {path} has {links} hard links, so it may also be a file inside a repository. "
                         "Copy it to a file of its own outside every repository.")
    return path


def load(path):
    """The fingerprint file at `path`, checked: the format, a non-empty list of digests, the canary, and the
    self-check vector recomputed here. Refused inside this repository, which is public."""
    path = require_private(path, "the benchmark fingerprint file")
    try:
        raw = path.read_bytes()  # one read: hashed and parsed (GPT's review of 7c8041e, S1)
        data = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError) as e:
        raise SystemExit(f"Stop: the benchmark fingerprint file cannot be read ({e}).")
    file_sha256 = hashlib.sha256(raw).hexdigest()
    problems = []
    if not isinstance(data, dict) or data.get("format") != FORMAT or data.get("n") != N or data.get("short_n") != SHORT_N:
        problems.append(f"it is not format {FORMAT} with n = {N} and short_n = {SHORT_N} (an export of format /1 has no "
                        "short-text or paraphrase digests: make it again with the current Aidal-Benchmark)")
        data = {}
    if data and data.get("unicode_version") != unicodedata.unidata_version:
        # GPT's review of f21b613 (2): the vector covers only its own characters, so a file made with other
        # Unicode data can split other words differently and match nothing
        problems.append(f"it was made with Unicode {data.get('unicode_version')} and this Python has Unicode "
                        f"{unicodedata.unidata_version} (make it again with a Python of this Unicode version)")
    got = data.get("runs")
    if not isinstance(got, list) or not got or not all(isinstance(d, str) and HEX.fullmatch(d) for d in got):
        problems.append("its runs are not a non-empty list of SHA-256 digests")
    check = data.get("self_check")
    check = check if isinstance(check, dict) else {}  # GPT's review of f21b613 (3): refuse, never crash
    if check.get("text") != VECTOR_TEXT or list(check.get("runs") or ()) != list(VECTOR_RUNS):
        problems.append("its self-check is not the shared vector")
    elif runs(words(VECTOR_TEXT)) != list(VECTOR_RUNS):
        problems.append("this Python splits the vector's words differently (Unicode data changed)")
    bank = data.get("bank_sha256")
    if not (isinstance(bank, str) and HEX.fullmatch(bank)):
        problems.append("it names no bank (bank_sha256 is not a SHA-256 digest)")
    sources = data.get("sources")
    splits = sources.get("splits") if isinstance(sources, dict) else None
    if not (isinstance(splits, list) and splits and all(isinstance(x, str) and x for x in splits)):
        problems.append("it names no splits it covers (sources.splits)")
    elif len(set(splits)) != len(splits) or not set(splits) <= set(SPLITS):
        problems.append(f"its splits are not distinct names from {', '.join(SPLITS)}")
    count = lambda k: sources.get(k) if isinstance(sources, dict) and type(sources.get(k)) is int else None  # noqa: E731
    if not ((count("files") or 0) >= 1 and (count("texts") or 0) >= 1 and count("prompts") is not None
            and count("prompts") >= 0 and count("texts_under_n_words") is not None
            and 0 <= count("texts_under_n_words") <= count("texts")):
        problems.append("its counts cannot describe a bank (sources: files and texts at least 1, prompts 0 or more, "
                        "texts_under_n_words from 0 to texts, each a whole number)")
    short = _short(data.get("short"))
    if short is None:
        problems.append(f"its short texts are not whole-text digests by word count (1 to {N - 1}) and a list of "
                        f"{SHORT_N}-word run digests")
    para = data.get("paraphrases")
    para = para if isinstance(para, dict) else {}
    para_short = _short(para.get("short"))
    if not (isinstance(para.get("rules"), str) and para["rules"] and _count(para.get("texts"))
            and _count(para.get("variants")) and _digests(para.get("runs")) is not None and para_short is not None):
        problems.append("its paraphrases are not a set of rules named, counts of texts and variants, 8-word run digests "
                        "and short-text digests")
    canary = data.get("canary")
    canary = canary if isinstance(canary, dict) else {}
    if not (type(canary.get("words")) is int and canary["words"] > 0  # not a bool (GPT's review of 2fcfc0c, N1)
            and isinstance(canary.get("sha256"), str) and HEX.fullmatch(canary["sha256"])):
        problems.append("its canary is not a word count above 0 and a digest")
    if not problems:
        counts = {"short": {"whole": sum(len(v) for v in short[0].values()), "runs": len(short[1])},
                  "paraphrases": {"rules": para["rules"], "texts": para["texts"], "variants": para["variants"],
                                  "runs": len(para["runs"]), "whole": sum(len(v) for v in para_short[0].values()),
                                  "short_runs": len(para_short[1])}}
        entry = pinned(file_sha256)
        if entry is None:
            problems.append(f"it is not pinned in {PIN_PATH.name}: the owner pins an export by its hash once it is "
                            "made from the benchmark (BENCHMARK_FINGERPRINTS.md)")
        elif entry.get("status") != "approved":
            problems.append(f"its pin in {PIN_PATH.name} is {entry.get('status')!r}, not approved")
        else:
            for key, got_value in (("bank_sha256", bank), ("runs", len(got)), ("sources", sources),
                                   ("unicode_version", data.get("unicode_version")), ("format", FORMAT),
                                   ("short", counts["short"]), ("paraphrases", counts["paraphrases"])):
                if entry.get(key) != got_value:
                    problems.append(f"its {key} is not its pin's in {PIN_PATH.name}")
    if problems:
        raise SystemExit(f"Stop: {path} is not a benchmark fingerprint file this gate can use: "
                         + "; ".join(problems) + ".")
    return {"runs": set(got), "canary": (canary["words"], canary["sha256"]), "file_sha256": file_sha256,
            "bank_sha256": bank, "sources": sources, "splits": sorted(splits),
            "unicode_version": data.get("unicode_version"), "benchmark_commit": entry.get("benchmark_commit"),
            "short_whole": short[0], "short_runs": short[1], "para_runs": set(para["runs"]),
            "para_whole": para_short[0], "para_short_runs": para_short[1], **counts}


def _count(x):
    return type(x) is int and x >= 0  # not a bool (GPT's review of 2fcfc0c, N1)


def _digests(x):
    """A list of SHA-256 digests (it may be empty) as a set, or None."""
    if isinstance(x, list) and all(isinstance(d, str) and HEX.fullmatch(d) for d in x):
        return set(x)
    return None


def _short(x):
    """A file's short-text digests, {"whole": {"1": [...], ..., "7": [...]}, "runs": [...]}, as ({k: set}, set),
    or None if they are not that."""
    if not isinstance(x, dict) or not isinstance(x.get("whole"), dict):
        return None
    if sorted(x["whole"]) != sorted(str(k) for k in range(1, N)):
        return None
    whole = {k: _digests(x["whole"][str(k)]) for k in range(1, N)}
    runs4 = _digests(x.get("runs"))
    if runs4 is None or any(v is None for v in whole.values()):
        return None
    return whole, runs4


def pinned(file_sha256, section="exports"):
    """The pin entry of the export (or, with section "embeddings", the embeddings file) hashing to
    `file_sha256`, or None."""
    try:
        entries = json.loads(PIN_PATH.read_text(encoding="utf-8")).get(section, {})
    except (OSError, ValueError, AttributeError) as e:
        raise SystemExit(f"Stop: {PIN_PATH.name} cannot be read ({e}).")
    entry = entries.get(file_sha256) if isinstance(entries, dict) and isinstance(file_sha256, str) else None
    return entry if isinstance(entry, dict) else None


def pinned_embeddings(file_sha256):
    """The pin entry of the semantic layer's embeddings file hashing to `file_sha256` (benchmark_semantic.py), or
    None. Here, not there, so train.py's check needs no file the launchers do not mount."""
    return pinned(file_sha256, "embeddings")


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


def id_sha256(rid):
    """A record's ID as the scan reports it: a hash prefix, never the ID itself, which is the corpus's text too
    and can hold the benchmark's (GPT's review of f21b613, 1)."""
    return hashlib.sha256(json.dumps(rid, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:12]


def record_words(r):
    """A record as one sequence of words: the words of each of its strings of two words or more, in order. Every
    run of each such string is a run of the sequence, and a text split across two fields (two turns) is whole in
    it; a one-word string, such as a turn's role, would split it and can hold nothing looked for."""
    out = []
    for text in _strings(r):
        ws = words(text)
        if len(ws) >= 2:
            out += ws
    return out


def _grams(ws, sizes):
    """{k: the digest of every k consecutive words of ws} for each k of `sizes`: runs(ws, k), from one encoding."""
    b = " ".join(ws).encode("utf-8")
    starts = [0]
    for w in ws:
        starts.append(starts[-1] + len(w.encode("utf-8")) + 1)
    return {k: [hashlib.sha256(b[starts[i]:starts[i + k] - 1]).hexdigest() for i in range(len(ws) - k + 1)]
            for k in sizes}


def scan(corpus, fp):
    """Every record of `corpus` (JSONL with id and text; a line that is not a JSON object is a text of its
    own) that holds benchmark digests. `matches` refuse the corpus: an 8-word run of a benchmark text or of a
    paraphrase canary, the canary, or the whole text of a short text of WHOLE_REFUSE words or more. `review` go to
    the owner's review queue: a 4-word run of a short text, or the whole text of one of WHOLE_REVIEW to
    WHOLE_REFUSE - 1 words. Each names its line number, a hash prefix of its ID, counts and up to five digest
    prefixes: no text, and no ID."""
    k, canary = fp["canary"]
    whole = {n: fp["short_whole"][n] | fp["para_whole"][n] for n in range(1, N)}
    short_runs = fp["short_runs"] | fp["para_short_runs"]
    sizes = {N, k, SHORT_N} | {n for n in range(WHOLE_REVIEW, N) if whole[n]}
    found, review, records = [], [], 0
    h = hashlib.sha256()  # the hash of the bytes scanned, from the same read (Fable's review of dbc6821)
    with open(corpus, "rb") as f:
        for number, raw in enumerate(f, 1):
            h.update(raw)
            line = raw.decode("utf-8")
            if not line.strip():
                continue
            records += 1
            try:
                r = json.loads(line)
            except ValueError:
                r = None
            if not isinstance(r, dict):  # a legacy text corpus: each line is its own text
                r = {"id": None, "text": line}
            # every string in the record, under any key (Fable's benchmark review of dbc6821), as one sequence
            g = _grams(record_words(r), {n for n in sizes if n > 0})
            hits = [d for d in g[N] if d in fp["runs"]]
            para = [d for d in g[N] if d in fp["para_runs"]]
            has_canary = canary in g.get(k, ())
            whole_hits = [d for n in range(WHOLE_REFUSE, N) for d in g.get(n, ()) if d in whole[n]]
            m = {"line": number, "id_sha256": id_sha256(r.get("id"))}
            if hits or para or has_canary or whole_hits:
                m.update(runs=len(hits), digests=sorted({d[:12] for d in hits + para + whole_hits})[:5])
                if para:
                    m["paraphrase_runs"] = len(para)
                if whole_hits:
                    m["whole"] = len(whole_hits)
                if has_canary:
                    m["canary"] = True
                found.append(m)
                continue
            near = [d for n in range(WHOLE_REVIEW, min(WHOLE_REFUSE, N)) for d in g.get(n, ()) if d in whole[n]]
            runs4 = [d for d in g[SHORT_N] if d in short_runs]
            if near or runs4:
                review.append({**m, "layer": "short", "whole": len(near), "runs4": len(runs4),
                               "digests": sorted({d[:12] for d in near + runs4})[:5]})
    return {"records": records, "matches": found, "review": review, "sha256": h.hexdigest()}


def check(corpus, path):
    """For policy_gate.py run-file: the run file's record of the check and the review queue's entries of the
    short-text layer, or a stop naming the records that refuse the corpus."""
    fp = load(path)
    got = scan(corpus, fp)
    if got["matches"]:
        ids = ", ".join(f"line {m['line']} (ID hash {m['id_sha256']})" for m in got["matches"][:20])
        more = f" and {len(got['matches']) - 20} more" if len(got["matches"]) > 20 else ""
        raise SystemExit(f"Stop: {len(got['matches'])} corpus records hold Aidal-Benchmark text (exact 8-word runs of its "
                         f"texts or paraphrase canaries, its canary, or a short text whole): {ids}{more}. Leave them out "
                         "of the build (build_v9_english.py build --exclude), or ask the benchmark's owner whether the "
                         "item is the one to change.")
    record = {"format": FORMAT, "file_sha256": fp["file_sha256"], "bank_sha256": fp["bank_sha256"],
              "benchmark_commit": fp["benchmark_commit"], "runs": len(fp["runs"]), "sources": fp["sources"],
              "unicode_version": fp["unicode_version"], "splits": fp["splits"], "short": fp["short"],
              "paraphrases": fp["paraphrases"], "whole_refuse": WHOLE_REFUSE, "whole_review": WHOLE_REVIEW,
              "corpus_sha256": got["sha256"], "records": got["records"], "matches": 0, "review": len(got["review"])}
    return record, got["review"]


def require_clean(corpus, path):
    """The run file's record of the check (check), or a stop naming the records."""
    return check(corpus, path)[0]


# what a pin entry says of its export, and train.py compares with the run file's record of the check
PINNED = ("bank_sha256", "runs", "benchmark_commit", "sources", "unicode_version", "format", "short", "paraphrases")
# what an embeddings pin entry says, and train.py compares with the run file's record of the semantic scan: every
# field run-file compares (benchmark_semantic.DESCRIBED, the threshold and the benchmark commit; break test of
# a714e75, H10; the code that made the vectors, H7)
EMBEDDINGS_PINNED = ("model", "dtype", "prefix", "pooling", "weights_sha256", "embed_cjs_sha256",
                     "transformers_js_version", "onnxruntime_node_version", "dim", "count", "window", "min_words",
                     "bank_sha256", "texts_sha256", "threshold", "benchmark_commit")


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Find Aidal-Benchmark's fingerprinted text in a training corpus.")
    ap.add_argument("--fingerprints", required=True, help="the file `python -m aidalbench fingerprints` wrote")
    ap.add_argument("corpus")
    a = ap.parse_args()
    fp = load(a.fingerprints)
    got = scan(a.corpus, fp)
    print(f"{len(got['matches'])} of the {got['records']} corpus records hold benchmark fingerprints "
          f"({len(fp['runs'])} runs, fingerprint file {fp['file_sha256'][:12]}, bank {str(fp['bank_sha256'])[:12]}); "
          f"{len(got['review'])} more for review (a {SHORT_N}-word run or the whole of a short text)")
    for m in got["matches"]:
        print(json.dumps(m))
    for m in got["review"]:
        print(json.dumps(m))
    sys.exit(1 if got["matches"] else 0)


if __name__ == "__main__":
    main()
