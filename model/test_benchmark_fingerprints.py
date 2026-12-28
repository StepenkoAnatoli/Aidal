"""The benchmark fingerprint check (model/BENCHMARK_FINGERPRINTS.md): a training corpus that holds any
8-word run of Aidal-Benchmark's text or of its paraphrase canaries, its canary, or a short text of it whole, is
refused; a 4-word run of a short text goes to the review queue. Fixtures are synthetic: no benchmark text is in
this repository. Standard library only."""
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

import benchmark_fingerprints as bf

HERE = Path(__file__).resolve().parent

# the shared vector, the same in Aidal-Benchmark's tests/test_fingerprints.py
VECTOR_TEXT = "The Straße café’s ﬁle opens 10–12 on ＭＯＮＤＡＹ, £5 entry: שָׁלוֹם."
VECTOR_WORDS = ["the", "strasse", "café", "s", "file", "opens", "10", "12", "on", "monday", "5", "entry",
                "שָׁלוֹם"]
VECTOR_RUNS = [
    "04b49c960b7d3a9984c0f65cd251e8bb631ee9fa3009358f65aea692cfeb5010",
    "bbd2f60a0a6a167d4ce6582fc7a8a0bc9c3765e3af510e0115d7e90754f40263",
    "3b8c7e85beaadf0732be5d6a460039a6027fd40e9f7d8cd94233e0fda25c6203",
    "6e15bf9e39c7f6c59ee7d337a56194fa01a53c7fb9e44743892b957cd1a0b139",
    "28aa0dd3d5dc50a3bb9adaa671a0155ddd3a8de8264100278e33a1e8bb2281fd",
    "a2e7f0013cef7829f5df3ce315cb180e53a0588c7badbf837445dcd4cea97409",
]
CANARY = "SYNTHETIC-CANARY 0000aaaa: fixture only"
BENCH_TEXT = "the quayside clinic will call you back about the refund before friday noon"


def _digest(words):
    return hashlib.sha256(" ".join(words).encode("utf-8")).hexdigest()


REAL_PIN = bf.PIN_PATH  # the committed pin, before the tests point the module at their own


def use_test_pin():
    """The pin the tests use: a file of their own, set once per process (the committed one pins real exports
    only). fingerprint_file adds each file it writes to it."""
    if bf.PIN_PATH == REAL_PIN:
        folder = Path(tempfile.mkdtemp())
        __import__("atexit").register(shutil.rmtree, folder, True)
        bf.PIN_PATH = folder / "benchmark-fingerprints.lock.json"
        bf.PIN_PATH.write_text(json.dumps({"exports": {}}), encoding="utf-8")
    return bf.PIN_PATH


def _counts(data):
    """What a pin entry says of an export's short-text and paraphrase digests (None for a malformed file)."""
    try:
        short, para = data["short"], data["paraphrases"]
        return {"short": {"whole": sum(len(v) for v in short["whole"].values()), "runs": len(short["runs"])},
                "paraphrases": {"rules": para["rules"], "texts": para["texts"], "variants": para["variants"],
                                "runs": len(para["runs"]),
                                "whole": sum(len(v) for v in para["short"]["whole"].values()),
                                "short_runs": len(para["short"]["runs"])}}
    except (KeyError, TypeError, AttributeError):
        return {"short": None, "paraphrases": None}


def pin(path, status="approved", **changes):
    """Add the fingerprint file at `path` to the tests' pin, as the owner would pin an export."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    entry = {"status": status, "format": data.get("format") if isinstance(data, dict) else None,
             "bank_sha256": data.get("bank_sha256"), "runs": len(data.get("runs") or ()),
             "sources": data.get("sources"), "unicode_version": data.get("unicode_version"),
             "benchmark_commit": "0" * 40, "command": "python -m aidalbench fingerprints --out <outside>",
             **_counts(data)}
    entry.update(changes)
    p = use_test_pin()
    pinned = json.loads(p.read_text(encoding="utf-8"))
    pinned["exports"][bf.sha256_file(path)] = entry
    p.write_text(json.dumps(pinned), encoding="utf-8")


def unpin(path, kind="exports"):
    """Take the file at `path` out of the tests' pin. The pin is one per process and keyed by the file's hash, so
    without this a file made unpinned has the entry of any earlier test's file of the same bytes."""
    p = use_test_pin()
    pinned = json.loads(p.read_text(encoding="utf-8"))
    pinned.get(kind, {}).pop(bf.sha256_file(path), None)
    p.write_text(json.dumps(pinned), encoding="utf-8")


def under_test_pin(script, stand_in=False):
    """The command line that runs `script` (benchmark_fingerprints.py or policy_gate.py) with the tests' pin in
    place of the committed one: the subprocess tests' files are pinned there only. `stand_in`: the semantic
    layer's model replaced by test_benchmark_semantic's stand-in (imported first: it sets no pin of its own)."""
    model = ("import benchmark_semantic, test_benchmark_semantic as t; benchmark_semantic.NodeModel = t.StandInModel; "
             if stand_in else "")
    boot = ("import runpy, sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); " + model +
            "import benchmark_fingerprints as bf; bf.PIN_PATH = Path(sys.argv[2]); sys.argv = sys.argv[3:]; "
            "bf.main() if Path(sys.argv[0]).name == 'benchmark_fingerprints.py' "
            "else runpy.run_path(sys.argv[0], run_name='__main__')")  # run as a script, the module would be new
    return [sys.executable, "-c", boot, str(HERE), str(use_test_pin()), str(script)]


def _short_digests(texts):
    """The short-text part of an export for `texts`: whole-text digests by word count, and 4-word runs."""
    whole, runs4 = {str(k): set() for k in range(1, 8)}, set()
    for t in texts:
        ws = bf.words(t)
        if 1 <= len(ws) < 8:
            whole[str(len(ws))].add(_digest(ws))
            runs4.update(bf.runs(ws, 4))
    return {"whole": {k: sorted(v) for k, v in whole.items()}, "runs": sorted(runs4)}


def fingerprint_file(folder, texts=(BENCH_TEXT,), canary_text=CANARY, pinned="approved", paraphrase_texts=(), **changes):
    """A fingerprint file as Aidal-Benchmark writes one (format /2), built from synthetic texts (long and short) and
    synthetic paraphrase canaries, and pinned in the tests' pin with status `pinned` (None: not pinned)."""
    runs = sorted({d for t in texts for d in bf.runs(bf.words(t))})
    cw = bf.words(canary_text)
    data = {"format": "aidal-benchmark-fingerprints/2", "n": 8, "short_n": 4,
            "unicode_version": unicodedata.unidata_version, "runs": runs, "short": _short_digests(texts),
            "paraphrases": {"rules": "synthetic-test-rules/1", "texts": len(texts), "variants": len(paraphrase_texts),
                            "runs": sorted({d for t in paraphrase_texts for d in bf.runs(bf.words(t))}),
                            "short": _short_digests(paraphrase_texts)},
            "canary": {"words": len(cw), "sha256": _digest(cw)},
            "self_check": {"text": VECTOR_TEXT, "runs": VECTOR_RUNS},
            "sources": {"files": 1, "texts": len(texts), "texts_under_n_words": 0, "prompts": 0, "splits": ["dev"]},
            "bank_sha256": "0" * 64}
    data.update(changes)
    path = Path(folder) / "fingerprints.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    if pinned:
        pin(path, pinned)
    else:
        unpin(path)
    return path


def corpus(folder, texts):
    path = Path(folder) / "corpus.records.jsonl"
    path.write_text("".join(json.dumps({"id": f"test:{i}", "source": "test:toy", "text": t}) + "\n"
                            for i, t in enumerate(texts)), encoding="utf-8")
    return path


class Words(unittest.TestCase):
    def test_words_and_runs_follow_the_shared_vector(self):
        self.assertEqual(bf.words(VECTOR_TEXT), VECTOR_WORDS)
        self.assertEqual(bf.runs(bf.words(VECTOR_TEXT)), VECTOR_RUNS)

    def test_the_fast_word_split_is_the_rule_as_written(self):
        # words() uses a precomputed pattern; it must equal the per-character rule of the format
        def slow(text):
            t = unicodedata.normalize("NFKC", text).casefold()
            return "".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in t).split()
        rng = random.Random(20261224)
        pool = [chr(c) for c in list(range(32, 0x250)) + list(range(0x590, 0x600)) + list(range(0x2000, 0x2070))
                + list(range(0xFB00, 0xFB50)) + list(range(0xFF00, 0xFF60)) + [0x1F600, 0x10400, 0xE0041]]
        for _ in range(2000):
            text = "".join(rng.choice(pool) for _ in range(rng.randrange(1, 40)))
            self.assertEqual(bf.words(text), slow(text), repr(text))


    def test_the_format_document_states_the_vector(self):
        doc = (HERE / "BENCHMARK_FINGERPRINTS.md").read_text(encoding="utf-8")
        self.assertIn(VECTOR_TEXT, doc)
        self.assertIn(" ".join(VECTOR_WORDS), doc)
        for d in VECTOR_RUNS:
            self.assertIn(d, doc)
        self.assertEqual(list(bf.VECTOR_RUNS), VECTOR_RUNS)
        self.assertEqual(bf.VECTOR_TEXT, VECTOR_TEXT)


class Load(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_a_good_file_loads(self):
        fp = bf.load(fingerprint_file(self.tmp))
        self.assertEqual(fp["runs"], set(bf.runs(bf.words(BENCH_TEXT))))

    def test_a_file_that_breaks_the_format_is_refused(self):
        cases = {"format": {"format": "aidal-benchmark-fingerprints/3"}, "n": {"n": 10}, "short_n": {"short_n": 3},
                 "format 1": {"format": "aidal-benchmark-fingerprints/1"},
                 "empty": {"runs": []}, "not hex": {"runs": ["xyz"]},
                 "self check": {"self_check": {"text": VECTOR_TEXT, "runs": VECTOR_RUNS[:-1]}},
                 "other vector": {"self_check": {"text": "eight words of some other text right here now",
                                                 "runs": bf.runs(bf.words("eight words of some other text right here now"))}},
                 "canary": {"canary": {"words": 0, "sha256": "0" * 64}}}
        for name, change in cases.items():
            with self.subTest(name):
                with self.assertRaises(SystemExit):
                    bf.load(fingerprint_file(self.tmp, **change))

    def test_a_file_inside_this_repository_is_refused(self):
        # the repository is public; the fingerprints are private like the benchmark items
        inside = Path(tempfile.mkdtemp(dir=HERE))
        try:
            with self.assertRaises(SystemExit) as e:
                bf.load(fingerprint_file(inside))
            self.assertIn("outside", str(e.exception))
        finally:
            for p in inside.iterdir():
                p.unlink()
            inside.rmdir()


class Scan(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.fp = bf.load(fingerprint_file(self.tmp))

    def test_a_record_holding_a_run_is_found_and_reported_without_its_text(self):
        hidden = "Hello. The Quayside clinic will call you back about the refund, before Friday."
        c = corpus(self.tmp, ["nothing of the benchmark is in this record at all, none of it", hidden])
        got = bf.scan(c, self.fp)
        self.assertEqual([m["line"] for m in got["matches"]], [2])
        self.assertEqual(got["matches"][0]["runs"], 5)  # its 12 shared words
        self.assertEqual(got["records"], 2)
        dumped = json.dumps(got)
        self.assertNotIn("quayside", dumped.casefold())
        self.assertTrue(all(len(d) == 12 for d in got["matches"][0]["digests"]))

    def test_the_canary_is_found_inside_a_record(self):
        c = corpus(self.tmp, ["some scraped page text then synthetic canary 0000aaaa fixture only and more"])
        got = bf.scan(c, self.fp)
        self.assertEqual(got["matches"], [{"line": 1, "id_sha256": bf.id_sha256("test:0"), "runs": 0, "digests": [],
                                           "canary": True}])

    def test_a_changed_word_in_every_window_is_not_found(self):
        # the format's stated limit: exact runs only ("later" is in every 8-word window)
        c = corpus(self.tmp, ["the quayside clinic will call you later about the refund before friday noon"])
        self.assertEqual(bf.scan(c, self.fp)["matches"], [])

    def test_a_plain_text_corpus_is_scanned_line_by_line(self):
        # a legacy text corpus (no JSON records) is still checked; train.py refuses it for its own reason
        c = self.tmp / "corpus.txt"
        c.write_text("Example one.\n\n" + BENCH_TEXT + "\n", encoding="utf-8")
        self.assertEqual([m["line"] for m in bf.scan(c, self.fp)["matches"]], [3])

    def test_the_command_exits_1_on_a_match_and_prints_no_text(self):
        clean = corpus(self.tmp, ["an ordinary record about fruit"])
        cmd = [*under_test_pin(HERE / "benchmark_fingerprints.py"), "--fingerprints",
               str(fingerprint_file(self.tmp))]
        got = subprocess.run(cmd + [str(clean)], capture_output=True, text=True)
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("0 of the 1 corpus records", got.stdout)
        dirty = corpus(self.tmp, [BENCH_TEXT])
        got = subprocess.run(cmd + [str(dirty)], capture_output=True, text=True)
        self.assertEqual(got.returncode, 1)
        self.assertIn('"line": 1', got.stdout)  # the line and an ID hash, never the ID (GPT's review of f21b613)
        self.assertIn(bf.id_sha256("test:0"), got.stdout)
        self.assertNotIn("quayside", (got.stdout + got.stderr).casefold())


class GptReviewOfPr32(unittest.TestCase):
    """GPT's review of f21b613."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.fp = fingerprint_file(self.tmp)

    def test_a_record_id_holding_benchmark_text_never_leaves_the_scan(self):
        # (1, blocking): the ID came verbatim from the corpus, and the refusal and the CLI printed it
        c = Path(self.tmp) / "corpus.records.jsonl"
        for rid in (BENCH_TEXT, {"note": BENCH_TEXT}, [BENCH_TEXT]):
            with self.subTest(id=type(rid).__name__):
                c.write_text(json.dumps({"id": rid, "source": "test:toy", "text": BENCH_TEXT}) + "\n", encoding="utf-8")
                with self.assertRaises(SystemExit) as e:
                    bf.require_clean(c, self.fp)
                self.assertIn("line 1", str(e.exception))
                self.assertNotIn("quayside", str(e.exception).casefold())
                out = subprocess.run([*under_test_pin(bf.__file__), "--fingerprints", str(self.fp), str(c)],
                                     capture_output=True, text=True)
                self.assertEqual(out.returncode, 1)
                self.assertIn('"line": 1', out.stdout)
                self.assertNotIn("quayside", (out.stdout + out.stderr).casefold())

    def test_a_file_made_on_another_unicode_version_is_refused(self):
        # (2): the vector covers only its own characters; a changed category elsewhere splits words differently
        for version in ("0.0.0", None):
            with self.subTest(version=version), self.assertRaises(SystemExit) as e:
                bf.load(fingerprint_file(self.tmp, unicode_version=version))
            self.assertIn("Unicode", str(e.exception))
        bf.load(fingerprint_file(self.tmp))  # the control

    def test_a_malformed_file_is_refused_not_crashed_on(self):
        # (3): self_check or canary of the wrong type raised AttributeError
        for key, value in (("self_check", []), ("canary", []), ("self_check", "x"), ("canary", 7), ("runs", {})):
            with self.subTest(key=key, value=value), self.assertRaises(SystemExit):
                bf.load(fingerprint_file(self.tmp, **{key: value}))
        path = Path(self.tmp) / "list.json"
        path.write_text("[]", encoding="utf-8")
        with self.assertRaises(SystemExit):
            bf.load(path)


class FableReviewOfDbc6821(unittest.TestCase):
    """Fable's reviews of dbc6821."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_a_file_that_names_no_bank_or_splits_is_refused(self):
        # security (2): a file made from the public vector alone, with no bank hash or sources, passed
        for changes in ({"bank_sha256": None}, {"bank_sha256": "x"}, {"sources": None}, {"sources": {}},
                        {"sources": {"splits": []}}, {"sources": {"splits": "dev"}}):
            with self.subTest(changes=changes), self.assertRaises(SystemExit):
                bf.load(fingerprint_file(self.tmp, **changes))
        bf.load(fingerprint_file(self.tmp))  # the control

    def test_the_record_names_the_splits_checked(self):
        # security (2): an export without the final test looked the same as a full one
        c = corpus(self.tmp, ["nothing from the benchmark here"])
        got = bf.require_clean(c, fingerprint_file(self.tmp))
        self.assertEqual(got["splits"], ["dev"])

    def test_a_hard_link_or_a_file_in_any_git_checkout_is_refused(self):
        # security (5): a hard link to a file in this repository, or a file in another checkout of it, passed
        fp = fingerprint_file(self.tmp)
        link = Path(self.tmp) / "linked.json"
        try:
            os.link(fp, link)
        except OSError as e:
            self.skipTest(f"no hard link here: {e}")
        with self.assertRaises(SystemExit) as e:
            bf.load(link)
        self.assertIn("link", str(e.exception))
        os.unlink(link)
        checkout = Path(self.tmp) / "other-checkout"
        (checkout / ".git").mkdir(parents=True)
        inside = checkout / "fp.json"
        inside.write_bytes(fp.read_bytes())
        with self.assertRaises(SystemExit) as e:
            bf.load(inside)
        self.assertIn("git", str(e.exception))
        bf.load(fp)  # the control

    def test_a_path_into_this_repository_by_a_bind_mount_is_refused(self):
        # break test of a714e75, H15: require_private judged "inside this repository" by path, so this repository's
        # model folder bind-mounted elsewhere (as in a container) took a private file inside the repository
        if not shutil.which("unshare") or not shutil.which("mount"):
            self.skipTest("no unshare or mount here: a bind mount needs a user and mount namespace (Linux)")
        mnt = Path(self.tmp) / "elsewhere" / "mnt"
        mnt.mkdir(parents=True)
        child = ("import sys; sys.path.insert(0, sys.argv[1]); from pathlib import Path; import benchmark_fingerprints "
                 "as bf\nfor p in sys.argv[2:]:\n    try:\n        bf.require_private(p, 'a test file', must_exist=False)"
                 "\n        print('accepted')\n    except SystemExit:\n        print('refused')")
        try:  # the mount is this namespace's only, and ends with it; nothing is written
            got = subprocess.run(["unshare", "-rm", "sh", "-c", 'mount --bind "$1" "$2" && shift 2 && exec "$@"', "sh",
                                  str(HERE), str(mnt), sys.executable, "-B", "-c", child, str(HERE),
                                  str(mnt / "queue.json"), str(HERE / "queue.json"), str(Path(self.tmp) / "queue.json")],
                                 capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as e:
            self.skipTest(f"no user and mount namespace here ({e})")
        if got.returncode != 0 or not got.stdout.strip():
            self.skipTest(f"no user and mount namespace or bind mount here ({got.stderr.strip()[-200:]})")
        # through the mount; the direct path (the control); a private folder (the control)
        self.assertEqual(got.stdout.split(), ["refused", "refused", "accepted"])

    def test_benchmark_text_under_any_key_of_a_record_is_found(self):
        # benchmark review (7): prompts under a "prompt" or "messages" key were not scanned
        fp = bf.load(fingerprint_file(self.tmp))
        c = Path(self.tmp) / "corpus.records.jsonl"
        rows = [{"id": "a", "text": "fine", "prompt": BENCH_TEXT},
                {"id": "b", "text": "fine", "messages": [{"role": "user", "content": BENCH_TEXT}]},
                {"id": "c", "text": "fine"}]
        c.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        self.assertEqual([m["line"] for m in bf.scan(c, fp)["matches"]], [1, 2])

    def test_the_recorded_corpus_hash_is_of_the_bytes_scanned(self):
        # Fable's correctness review of dbc6821 (7): the scan and the hash were two reads of the corpus
        from unittest.mock import patch
        fp = fingerprint_file(self.tmp)
        c = corpus(self.tmp, ["nothing from the benchmark here"])
        real = bf.sha256_file

        def no_second_read(path):
            if Path(path) == Path(c):
                raise AssertionError("the corpus was read a second time to hash it")
            return real(path)

        with patch.object(bf, "sha256_file", no_second_read):
            got = bf.require_clean(c, fp)
        self.assertEqual(got["corpus_sha256"], real(c))



class GptReviewOf7c8041e(unittest.TestCase):
    """GPT's review of 7c8041e: a fingerprint file was checked for its shape only, so one made from unrelated text,
    with an all-zero bank hash and the public vector, passed and checked nothing (B1); it was parsed and hashed in
    two reads (S1); its counts were not checked (S2); no test tampered with its runs (S3). An export is now used
    only if model/benchmark-fingerprints.lock.json pins its hash as approved."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_an_export_the_pin_does_not_approve_is_refused(self):
        for status in (None, "pending", "revoked"):
            with self.subTest(status=status), self.assertRaises(SystemExit) as e:
                bf.load(fingerprint_file(self.tmp, pinned=status))
            self.assertIn("benchmark-fingerprints.lock.json", str(e.exception))

    def test_a_file_made_unpinned_is_not_pinned_by_an_earlier_entry(self):
        # break test of a714e75, random order: the tests' pin is one per process and keyed by the file's hash, so a
        # file made with pinned=None loaded when an earlier test had pinned the same bytes as approved
        approved = fingerprint_file(self.tmp)
        (self.tmp / "unpinned").mkdir()
        path = fingerprint_file(self.tmp / "unpinned", pinned=None)
        self.assertEqual(path.read_bytes(), approved.read_bytes())
        with self.assertRaises(SystemExit) as e:
            bf.load(path)
        self.assertIn("not pinned", str(e.exception))

    def test_runs_changed_under_the_same_bank_hash_are_refused(self):
        path = fingerprint_file(self.tmp)
        data = json.loads(path.read_text(encoding="utf-8"))
        data["runs"] = bf.runs(bf.words("an unrelated synthetic sentence of more than eight words here"))
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        with self.assertRaises(SystemExit) as e:
            bf.load(path)
        self.assertIn("not pinned", str(e.exception))

    def test_a_file_that_differs_from_its_pin_entry_is_refused(self):
        for change in (dict(runs=99), dict(bank_sha256="1" * 64), dict(sources={"files": 2})):
            path = fingerprint_file(self.tmp, pinned=None)
            pin(path, **change)
            with self.subTest(change=change), self.assertRaises(SystemExit) as e:
                bf.load(path)
            self.assertIn("pin", str(e.exception))

    def test_counts_that_cannot_describe_a_bank_are_refused(self):
        base = {"files": 1, "texts": 1, "texts_under_n_words": 0, "prompts": 0, "splits": ["dev"]}
        for change in ({"files": 0}, {"texts": 0}, {"texts_under_n_words": 2}, {"prompts": -1}, {"files": "1"},
                       {"splits": ["final"]}, {"splits": ["dev", "dev"]}, {"prompts": None}):
            with self.subTest(change=change), self.assertRaises(SystemExit):
                bf.load(fingerprint_file(self.tmp, sources={**base, **change}))

    def test_the_file_is_hashed_from_the_bytes_parsed(self):
        from unittest.mock import patch
        path = fingerprint_file(self.tmp)
        real = bf.sha256_file

        def no_second_read(p):
            if Path(p) == path.resolve():
                raise AssertionError("the fingerprint file was read again to hash it")
            return real(p)

        with patch.object(bf, "sha256_file", no_second_read):
            self.assertEqual(bf.load(path)["file_sha256"], real(path))

    def test_the_committed_pin_holds_counts_and_hashes_only(self):
        data = json.loads(REAL_PIN.read_text(encoding="utf-8"))
        self.assertTrue(data["exports"])
        for h, entry in data["exports"].items():
            self.assertRegex(h, "^[0-9a-f]{64}$")
            self.assertIn(entry["status"], ("pending", "approved", "revoked"))
            self.assertRegex(entry["bank_sha256"], "^[0-9a-f]{64}$")
            self.assertRegex(entry["benchmark_commit"], "^[0-9a-f]{40}$")
            self.assertIsInstance(entry["runs"], int)
            self.assertEqual(set(entry["sources"]), {"files", "texts", "texts_under_n_words", "prompts", "splits"})
        self.assertNotIn("runs\": [", REAL_PIN.read_text(encoding="utf-8"))  # no digests, so no list of runs


class GptReviewOf2fcfc0c(unittest.TestCase):
    COMMITTED = "10723d358613015be7de35c8ea94a4b52412c0a8844df358152f433b01e0bbb4"  # Aidal-Benchmark fdbebcf's export

    def test_the_production_pin_is_the_committed_file_and_holds_the_export_as_pending(self):
        # GPT's review of 2fcfc0c: every other test reads its own pin, so a loader pointed at the wrong pin file passed
        self.assertEqual(REAL_PIN, HERE / "benchmark-fingerprints.lock.json")
        got = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); "
                              "import benchmark_fingerprints as bf; e = bf.pinned(sys.argv[2]); "
                              "print(bf.PIN_PATH.name, e['status'], e['benchmark_commit'])", str(HERE), self.COMMITTED],
                             capture_output=True, text=True)
        self.assertEqual(got.stdout.split(), ["benchmark-fingerprints.lock.json", "pending",
                                              "fdbebcfb5ff27b9a3be1158c962432ab97839246"], got.stderr)

    def test_a_canary_word_count_that_is_a_boolean_is_refused(self):
        # the same review (N1): isinstance(True, int) holds, so words: true passed the canary's shape check
        with tempfile.TemporaryDirectory() as tmp:
            path = fingerprint_file(tmp, canary={"words": True, "sha256": "0" * 64})
            with self.assertRaises(SystemExit) as e:
                bf.load(path)
            self.assertIn("canary", str(e.exception))


SHORT_TEXT = "Ring the Quayside desk now"  # a synthetic short benchmark text (5 words)
LONG_TEXT = ("The harbour office keeps every spare valve for the Quayside clinic until the end of the month "
             "and then sends it back")  # a synthetic long one (22 words)
PARAPHRASE = "the quayside surgery is going to ring you about the repayment ahead of friday noon"  # a synthetic canary
CLEAN = ["An ordinary record about apples, pears and the price of fruit at a market in the north of the county.",
         "User: what time does the museum open? Assistant: It opens at nine on weekdays and ten at the weekend.",
         "The ship left the harbour at dawn, and the crew sang as the town grew small behind them."]


def records(folder, rows):
    """A corpus of the records `rows` (dicts, given an id each)."""
    path = Path(folder) / "corpus.records.jsonl"
    path.write_text("".join(json.dumps({"id": f"test:{i}", "source": "test:toy", **r}) + "\n"
                            for i, r in enumerate(rows)), encoding="utf-8")
    return path


class OwnerRequestOf27December(unittest.TestCase):
    """The owner's request of 27 December 2026: the gate caught exact 8-word runs of one string only, so a text
    under 8 words, a text split across two fields and a paraphrase passed. Adversarial regression tests of the
    exact layers, with invented texts (the semantic layer's are in test_benchmark_semantic.py)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.path = fingerprint_file(self.tmp, texts=(BENCH_TEXT, LONG_TEXT, SHORT_TEXT), paraphrase_texts=(PARAPHRASE,))
        self.fp = bf.load(self.path)

    def scan(self, rows):
        return bf.scan(records(self.tmp, rows), self.fp)

    def test_the_short_vector_is_the_shared_one(self):
        ws = bf.words(bf.SHORT_VECTOR_TEXT)
        self.assertEqual(ws, ["refund", "the", "strasse", "café", "s", "file"])
        self.assertEqual(_digest(ws), bf.SHORT_VECTOR_WHOLE)
        self.assertEqual(bf.runs(ws, 4), list(bf.SHORT_VECTOR_RUNS))
        doc = (HERE / "BENCHMARK_FINGERPRINTS.md").read_text(encoding="utf-8")
        for d in (bf.SHORT_VECTOR_TEXT, bf.SHORT_VECTOR_WHOLE) + bf.SHORT_VECTOR_RUNS:
            self.assertIn(d, doc)

    def test_a_text_split_across_two_fields_is_found(self):
        # each half is under 8 words, so no string alone held a run
        ws = BENCH_TEXT.split()
        got = self.scan([{"text": "fine", "messages": [{"role": "user", "content": " ".join(ws[:6])},
                                                       {"role": "assistant", "content": " ".join(ws[6:])}]}])
        self.assertEqual([m["line"] for m in got["matches"]], [1])
        self.assertEqual(got["matches"][0]["runs"], 6)

    def test_a_short_text_whole_in_a_record_refuses_or_is_queued_by_its_length(self):
        pool = iter(f"{a}{b}" for a in ("quay", "harb", "valv", "ledg", "zebr") for b in ("ing", "ed", "ster", "ly",
                                                                                         "ness", "ward", "ish"))
        made = {k: " ".join(next(pool) for _ in range(k)) for k in range(bf.WHOLE_REVIEW, 8)}  # no word shared
        fp = bf.load(fingerprint_file(self.tmp, texts=(BENCH_TEXT, *made.values())))
        for k, text in made.items():
            with self.subTest(words=k):
                got = bf.scan(records(self.tmp, [{"text": f"Then she said: {text.upper()}! And left."}]), fp)
                if k >= bf.WHOLE_REFUSE:
                    self.assertEqual([m["line"] for m in got["matches"]], [1])
                    self.assertEqual(got["matches"][0]["whole"], 1)
                else:
                    self.assertEqual(got["matches"], [])
                    self.assertEqual([(m["line"], m["layer"]) for m in got["review"]], [(1, "short")])
                    self.assertGreaterEqual(got["review"][0]["whole"], 1)

    def test_a_short_text_split_across_two_fields_is_found_whole(self):
        got = self.scan([{"text": "fine", "messages": [{"role": "user", "content": "Ring the"},
                                                       {"role": "assistant", "content": "Quayside desk now."}]}])
        entries = got["matches"] + got["review"]
        self.assertEqual([m["line"] for m in entries], [1])
        self.assertGreaterEqual(entries[0].get("whole", 0), 1)

    def test_a_4_word_run_of_a_short_text_is_queued_not_refused(self):
        got = self.scan([{"text": "Please ring the Quayside desk tomorrow instead."}])
        self.assertEqual(got["matches"], [])
        self.assertEqual([(m["line"], m["runs4"], m["whole"]) for m in got["review"]], [(1, 1, 0)])

    def test_a_short_text_under_the_review_length_is_not_looked_for(self):
        fp = bf.load(fingerprint_file(self.tmp, texts=(BENCH_TEXT, "quayside desk")))
        got = bf.scan(records(self.tmp, [{"text": "the quayside desk is shut"}]), fp)
        self.assertEqual((got["matches"], got["review"]), ([], []))
        self.assertGreater(bf.WHOLE_REVIEW, 2)

    def test_a_paraphrase_canary_copied_into_a_record_is_refused(self):
        got = self.scan([{"text": "From the archive: " + PARAPHRASE.capitalize() + "."}])
        self.assertEqual([m["line"] for m in got["matches"]], [1])
        self.assertEqual(got["matches"][0]["runs"], 0)  # none of the benchmark text's own runs
        self.assertEqual(got["matches"][0]["paraphrase_runs"], len(bf.runs(bf.words(PARAPHRASE))))

    def test_a_negated_long_text_is_found_by_its_unchanged_runs(self):
        ws = LONG_TEXT.split()
        negated = " ".join(ws[:11] + ["not"] + ws[11:])
        got = self.scan([{"text": "Notes. " + negated + "."}])
        self.assertEqual([m["line"] for m in got["matches"]], [1])
        self.assertEqual(got["matches"][0]["runs"], len(bf.runs(bf.words(LONG_TEXT))) - 7)  # the 7 runs across it

    def test_a_quoted_text_inside_other_text_is_found(self):
        got = self.scan([{"text": CLEAN[2] + ' He read out "' + LONG_TEXT + '" and the crew laughed. ' + CLEAN[0]}])
        self.assertEqual([m["line"] for m in got["matches"]], [1])
        self.assertEqual(got["matches"][0]["runs"], len(bf.runs(bf.words(LONG_TEXT))))

    def test_a_clean_corpus_passes_every_exact_layer(self):
        got = self.scan([{"text": t} for t in CLEAN] + [{"text": "fine", "messages": [
            {"role": "user", "content": CLEAN[0]}, {"role": "assistant", "content": CLEAN[1]}]}])
        self.assertEqual((got["records"], got["matches"], got["review"]), (4, [], []))

    def test_matches_and_review_entries_hold_no_text(self):
        got = self.scan([{"text": "x " + LONG_TEXT}, {"text": "Please ring the Quayside desk tomorrow instead."}])
        self.assertEqual((len(got["matches"]), len(got["review"])), (1, 1))
        dumped = json.dumps(got).casefold()
        for word in ("quayside", "harbour", "valve", "ring the"):
            self.assertNotIn(word, dumped)

    def test_check_returns_the_record_and_the_review_entries(self):
        c = records(self.tmp, [{"text": t} for t in CLEAN] + [{"text": "Please ring the Quayside desk tomorrow."}])
        record, queue = bf.check(c, self.path)
        self.assertEqual((record["format"], record["matches"], record["review"]), (bf.FORMAT, 0, 1))
        self.assertEqual((record["whole_refuse"], record["whole_review"]), (bf.WHOLE_REFUSE, bf.WHOLE_REVIEW))
        self.assertEqual([(m["line"], m["layer"]) for m in queue], [(4, "short")])
        self.assertEqual(record["short"], {"whole": 1, "runs": 2})
        self.assertEqual(record["paraphrases"]["runs"], len(bf.runs(bf.words(PARAPHRASE))))

    def test_the_command_lists_review_entries_and_exits_0_without_a_match(self):
        c = records(self.tmp, [{"text": "Please ring the Quayside desk tomorrow."}])
        got = subprocess.run([*under_test_pin(HERE / "benchmark_fingerprints.py"), "--fingerprints", str(self.path),
                              str(c)], capture_output=True, text=True)
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("1 more for review", got.stdout)
        self.assertIn('"layer": "short"', got.stdout)
        self.assertNotIn("quayside", got.stdout.casefold())

    def test_a_pin_that_misdescribes_the_short_or_paraphrase_digests_is_refused(self):
        for change in ({"short": {"whole": 99, "runs": 0}}, {"paraphrases": {"rules": "other"}}, {"format": None}):
            path = fingerprint_file(self.tmp, texts=(BENCH_TEXT, SHORT_TEXT), paraphrase_texts=(PARAPHRASE,), pinned=None)
            pin(path, **change)
            with self.subTest(change=change), self.assertRaises(SystemExit) as e:
                bf.load(path)
            self.assertIn("pin", str(e.exception))

    def test_malformed_short_or_paraphrase_digests_are_refused(self):
        for change in ({"short": None}, {"short": {"whole": {}, "runs": []}}, {"short": {"whole": {"1": ["x"]}}},
                       {"paraphrases": None}, {"paraphrases": {"rules": "r", "texts": -1, "variants": 0, "runs": [],
                                                                "short": _short_digests(())}},
                       {"paraphrases": {"rules": "r", "texts": True, "variants": 0, "runs": [], "short": _short_digests(())}}):
            with self.subTest(change=change), self.assertRaises(SystemExit):
                bf.load(fingerprint_file(self.tmp, **change))


if __name__ == "__main__":
    unittest.main()
