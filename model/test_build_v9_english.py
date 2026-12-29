"""The v9-C English corpus builder (build_v9_english.py), offline on small samples. Standard library only."""
import gzip
import importlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import policy_gate

b = importlib.import_module("build_v9_english")

Q = "How do I keep my bread from going stale so quickly at home?"
A = "Keep it in a cloth bag at room temperature, and freeze the slices you will not eat within two days."


def oasst(path, rows):
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write("\n".join(json.dumps(r) for r in rows) + "\n")
    return path


def message(mid, parent, role, text, **extra):
    return dict(message_id=mid, parent_id=parent, role=role, lang="en", text=text, synthetic=False,
                deleted=False, review_result=True, rank=0 if role == "assistant" else None, **extra)


class WindowsTextWrites:
    """Stands in for Windows's text-mode writes (break test of 4fe9b44, H6): a text file opened for writing under
    `root` with no newline argument has each "\n" written as "\r\n", as Python does where os.linesep is "\r\n"
    (the open() documentation: newline=None translates "\n" to os.linesep on output). It covers io.open and the
    builtin open, which pathlib's open and write_text go through, and counts the writes it changed. It stands in for
    that translation alone, not for Windows's paths or file locking. A file opened by its descriptor (os.fdopen on
    tempfile.mkstemp's) is translated where /proc/self/fd names the descriptor's file, as on Linux, where CI runs
    (break test of 9c9c127, H13); elsewhere (macOS, Windows) such a write is not translated, so a change to it
    passes there. A text write that reaches neither of the two opens (a TextIOWrapper made on a raw file) is not
    translated anywhere."""

    def __init__(self, root):
        self.root, self.changed, self.real = str(Path(root).resolve()), 0, io.open

    def under_root(self, file):
        if isinstance(file, int):  # a descriptor: the file /proc names for it, where there is one
            link = f"/proc/self/fd/{file}"
            if not os.path.exists(link):
                return False
            file = os.readlink(link)
        return isinstance(file, (str, os.PathLike)) and str(Path(file).resolve()).startswith(self.root)

    def open(self, file, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True, opener=None):
        if newline is None and "b" not in mode and any(c in mode for c in "wax+") and self.under_root(file):
            newline = "\r\n"
            self.changed += 1
        return self.real(file, mode, buffering, encoding, errors, newline, closefd, opener)

    def __enter__(self):
        self.patches = [patch.object(io, "open", self.open), patch("builtins.open", self.open)]
        for p in self.patches:
            p.start()
        return self

    def __exit__(self, *exc):
        for p in reversed(self.patches):
            p.stop()


def crlf_files(root):
    """The text files under `root` (.json, .jsonl, .txt) that hold a carriage return. Binary files (a .gz, a
    tokenizer's .model) can hold byte 13 by chance; the tests compare those by their hashes instead."""
    return sorted(str(p.relative_to(root)) for p in Path(root).rglob("*")
                  if p.is_file() and p.suffix in (".json", ".jsonl", ".txt") and b"\r" in p.read_bytes())


def remove_scratch(path):
    """Remove a test's scratch folder, git's read-only object files too (Windows will not delete those)."""
    import shutil
    import stat

    def writable_then_retry(func, name, _exc):
        os.chmod(name, stat.S_IWRITE)
        func(name)
    shutil.rmtree(path, onexc=writable_then_retry)


BOOK = """The Project Gutenberg eBook of A Test Book

This ebook is for the use of anyone anywhere in the United States and most other parts of the world.

*** START OF THE PROJECT GUTENBERG EBOOK A TEST BOOK ***

CHAPTER I.

It was a bright cold day in April, and the market opened early for the farmers.

Produced by volunteers at Project Gutenberg.

The farmers sold their apples by the basket and counted the coins twice.

*** END OF THE PROJECT GUTENBERG EBOOK A TEST BOOK ***

Section 1. General Terms of Use and Redistributing Project Gutenberg-tm electronic works
"""

RDF = ("<rdf:RDF><dcterms:rights>Public domain in the USA.</dcterms:rights><dcterms:creator>"
       "<pgterms:agent rdf:about=\"a\"><pgterms:deathdate>1817</pgterms:deathdate></pgterms:agent>"
       "</dcterms:creator></rdf:RDF>")


class ScratchTests(unittest.TestCase):
    def test_a_scratch_folder_holding_a_git_repository_is_removed(self):
        # break-test 2026-12-24: git writes its objects read-only, and on Windows rmtree(ignore_errors=True)
        # skipped them silently, so every test that made a clone left a folder in TEMP
        import subprocess
        tmp = Path(tempfile.mkdtemp())
        (tmp / "src").mkdir()
        (tmp / "src/a.json").write_text("[1]")
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull}
        git = ["git", "-C", str(tmp / "src"), "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "init", "-q", str(tmp / "src")], check=True)
        subprocess.run(git + ["add", "-A"], check=True, env=env)
        subprocess.run(git + ["commit", "-q", "-m", "t"], check=True, env=env)
        remove_scratch(tmp)
        self.assertFalse(tmp.exists())


class Oasst2Tests(unittest.TestCase):
    def pairs(self, rows):
        with tempfile.TemporaryDirectory() as tmp:
            return list(b.oasst2_pairs(oasst(Path(tmp) / "o.jsonl.gz", rows)))

    def test_a_human_pair_is_kept(self):
        self.assertEqual(self.pairs([message("p", None, "prompter", Q), message("a", "p", "assistant", A)]),
                         [("a", Q, A)])

    def test_synthetic_deleted_failed_lower_ranked_and_other_languages_are_dropped(self):
        # Fable's review of #29 (L4): the old filter never looked at `synthetic`
        # rank=None: GPT's review of 27eb5a4; only a reply explicitly ranked first is the top-ranked reply
        bad = [dict(synthetic=True), dict(deleted=True), dict(review_result=False), dict(rank=1), dict(lang="de"),
               dict(rank=None),
               # GPT's advice on the pending sources: a review must have passed, and no row may name a model
               dict(review_result=None), dict(model_name="some-model"), dict(synthetic=None)]
        for extra in bad:
            with self.subTest(**extra):
                rows = [message("p", None, "prompter", Q), {**message("a", "p", "assistant", A), **extra}]
                self.assertEqual(self.pairs(rows), [])
        rows = [{**message("p", None, "prompter", Q), "synthetic": True}, message("a", "p", "assistant", A)]
        self.assertEqual(self.pairs(rows), [], "a synthetic prompt is dropped too")

    def test_a_follow_up_prompt_is_dropped(self):
        # the first build: 8,125 of 12,698 pairs answered a follow-up ("Is that where avatar got its ideas
        # from?") without the turns before it, so the reply would be learnt without its context
        rows = [message("p", None, "prompter", Q), message("a", "p", "assistant", A),
                message("p2", "a", "prompter", "And how long does bread keep in the freezer then?"),
                message("a2", "p2", "assistant", "About three months, sliced, in a sealed bag with the air pressed out.")]
        self.assertEqual([x[0] for x in self.pairs(rows)], ["a"])

    def test_replies_that_speak_as_another_ai_are_dropped(self):
        for a in ("As an AI language model, I cannot keep bread fresh for you, sorry about that.",
                  "ChatGPT would tell you to keep the bread in a cloth bag at room temperature."):
            rows = [message("p", None, "prompter", Q), message("a", "p", "assistant", a)]
            self.assertEqual(self.pairs(rows), [], a)


class AbcdTests(unittest.TestCase):
    def test_turns_are_kept_and_actions_dropped(self):
        data = {"train": [{"convo_id": 7, "original": [
            ["customer", "Hi, I want to return a shirt I bought last week."],
            ["agent", "Sure, may I have your full name, please?"],
            ["action", "Searching the FAQ pages ..."],
            ["customer", "Joe Smith."]]}], "dev": [], "test": []}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "abcd.json.gz"
            with gzip.open(path, "wt", encoding="utf-8") as f:
                json.dump(data, f)
            self.assertEqual(list(b.abcd_dialogues(path)), [("7", "Customer: Hi, I want to return a shirt I bought "
                                                              "last week.\nAgent: Sure, may I have your full name, "
                                                              "please?\nCustomer: Joe Smith.")])


class DialogueSourceTests(unittest.TestCase):
    """Taskmaster-1 and MultiWOZ 2.2, added as pending v9-C sources by the owner (23 December 2026)."""

    def test_taskmaster_turns_are_kept_and_unlabelled_turns_and_one_sided_dialogues_dropped(self):
        data = [{"conversation_id": "dlg-1", "utterances": [
            {"speaker": "USER", "text": "Hi, I need a table for four tonight."},
            {"speaker": "", "text": "(noise)"},
            {"speaker": "ASSISTANT", "text": "Sure, which restaurant would you like?"}]},
            {"conversation_id": "dlg-2", "utterances": [{"speaker": "", "text": "nothing"}]},
            {"conversation_id": "dlg-3", "utterances": [{"speaker": "USER", "text": "Hello?"},
                                                        {"speaker": "USER", "text": "Anyone there?"}]}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps(data))
            self.assertEqual(list(b.taskmaster_dialogues(path)), [
                ("dlg-1", "Customer: Hi, I need a table for four tonight.\nAgent: Sure, which restaurant would you like?")])

    def test_multiwoz_turns_are_kept(self):
        data = [{"dialogue_id": "SNG0001.json", "services": ["taxi"], "turns": [
            {"speaker": "USER", "utterance": "I need a taxi to the station.", "frames": []},
            {"speaker": "SYSTEM", "utterance": "What time would you like to leave?", "frames": []}]}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dialogues_001.json"
            path.write_text(json.dumps(data))
            self.assertEqual(list(b.multiwoz_dialogues(path)), [
                ("SNG0001.json", "Customer: I need a taxi to the station.\nAgent: What time would you like to leave?")])

    def test_speakers_with_no_side_or_an_unknown_label_are_not_dialogues(self):
        # GPT's review of 783475b: ASSISTANT-only dialogues and unknown speaker labels were not tested
        with tempfile.TemporaryDirectory() as tmp:
            tm, mw = Path(tmp) / "tm.json", Path(tmp) / "mw.json"
            tm.write_text(json.dumps([
                {"conversation_id": "a", "utterances": [{"speaker": "ASSISTANT", "text": "Hello, how can I help?"},
                                                         {"speaker": "ASSISTANT", "text": "Still there?"}]},
                {"conversation_id": "b", "utterances": [{"speaker": "WIZARD", "text": "Hi."},
                                                         {"speaker": "USER", "text": "Book a table."}]},
                {"conversation_id": "c", "utterances": [{"speaker": "user", "text": "lower case"},
                                                         {"speaker": "ASSISTANT", "text": "Sure."}]}]))
            mw.write_text(json.dumps([{"dialogue_id": "d", "turns": [{"speaker": "SYSTEM", "utterance": "Hello."}]}]))
            self.assertEqual(list(b.taskmaster_dialogues(tm)), [])
            self.assertEqual(list(b.multiwoz_dialogues(mw)), [])

    def test_an_id_taskmaster_gives_several_dialogues_is_numbered_by_file_order(self):
        # found by the uniqueness check on the pinned woz-dialogs.json: one conversation_id, six different dialogues
        turn = lambda t: [{"speaker": "USER", "text": t}, {"speaker": "ASSISTANT", "text": "Sure."}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "woz-dialogs.json"
            path.write_text(json.dumps([{"conversation_id": "dlg-x", "utterances": turn("First.")},
                                        {"conversation_id": "dlg-y", "utterances": turn("Other.")},
                                        {"conversation_id": "dlg-x", "utterances": turn("Second.")}]))
            self.assertEqual([i for i, _ in b.taskmaster_dialogues(path)], ["dlg-x#1", "dlg-y", "dlg-x#2"])

    def _repo(self, files):
        import subprocess
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(remove_scratch, tmp)
        clone = tmp / "src"
        for name, text in files.items():
            (clone / name).parent.mkdir(parents=True, exist_ok=True)
            (clone / name).write_text(text)
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull}
        git = ["git", "-C", str(clone), "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "init", "-q", str(clone)], check=True)
        subprocess.run(git + ["add", "-A"], check=True, env=env)
        subprocess.run(git + ["commit", "-q", "-m", "t"], check=True, env=env)
        commit = lambda: subprocess.run(git + ["commit", "-q", "-am", "newer"], check=True, env=env)
        head = subprocess.check_output(["git", "-C", str(clone), "rev-parse", "HEAD"], text=True).strip()
        return tmp, clone, head, commit

    def test_a_git_source_is_pinned_to_its_commit_and_files(self):
        tmp, clone, head, commit = self._repo({"data/a.json": "[1]", "data/b.json": "[2]", "data/x/c.json": "[3]"})
        dest = tmp / "raw/src"
        entry = {"status": "pending", "files": {}}
        b._pin_clone(entry, clone, "data/*.json", dest)
        self.assertEqual(entry["revision"], head)
        sha = lambda t: __import__("hashlib").sha256(t.encode()).hexdigest()
        self.assertEqual(entry["files"], {"data/a.json": sha("[1]"), "data/b.json": sha("[2]")},
                         "the pattern matches files at its own depth only")
        self.assertEqual((dest / "data/a.json").read_text(), "[1]")
        before = json.dumps(entry)
        b._pin_clone(entry, clone, "data/*.json", dest)
        self.assertEqual(json.dumps(entry), before, "pinning again changes nothing")
        (clone / "data/a.json").write_text("[2]")
        commit()  # a newer commit
        with self.assertRaises(SystemExit) as e:
            b._pin_clone(entry, clone, "data/*.json", dest)
        self.assertIn("pinned commit", str(e.exception))
        self.assertEqual(json.dumps(entry), before, "a refusal leaves the entry as it was")

    def test_the_first_pin_takes_the_files_from_the_commit_not_the_working_tree(self):
        # GPT's review of 783475b: an edited or untracked file was copied and recorded under HEAD's commit
        tmp, clone, head, _ = self._repo({"data/a.json": "[1]"})
        (clone / "data/a.json").write_text("[edited, not committed]")
        (clone / "data/new.json").write_text("[untracked]")
        entry = {"status": "pending", "files": {}}
        b._pin_clone(entry, clone, "data/*.json", tmp / "raw/src")
        self.assertEqual(sorted(entry["files"]), ["data/a.json"])
        self.assertEqual((tmp / "raw/src/data/a.json").read_text(), "[1]")
        self.assertEqual(entry["files"]["data/a.json"], policy_gate.sha256_file(tmp / "raw/src/data/a.json"))

    def test_a_refused_pin_keeps_the_valid_local_copy(self):
        # GPT's review of 783475b: the clone's file replaced the valid copy before its hash was compared
        tmp, clone, head, commit = self._repo({"data/a.json": "[1]"})
        dest = tmp / "raw/src"
        entry = {"status": "pending", "files": {}}
        b._pin_clone(entry, clone, "data/*.json", dest)
        good = dict(entry, files=dict(entry["files"]))
        for case in ("other recorded bytes", "other recorded files", "newer commit"):
            with self.subTest(case=case):
                entry = json.loads(json.dumps(good))
                if case == "other recorded bytes":
                    entry["files"]["data/a.json"] = "0" * 64
                elif case == "other recorded files":
                    entry["files"]["data/gone.json"] = "0" * 64
                else:
                    (clone / "data/a.json").write_text("[2]")
                    commit()
                before = json.dumps(entry)
                with self.assertRaises(SystemExit):
                    b._pin_clone(entry, clone, "data/*.json", dest)
                self.assertEqual(json.dumps(entry), before)
                self.assertEqual((dest / "data/a.json").read_text(), "[1]", "the valid copy is kept")
                self.assertEqual(sorted(p.name for p in (dest / "data").iterdir()), ["a.json"], "no temporary file left")

    def test_the_multiwoz_pattern_takes_each_split_s_dialogues_only(self):
        # GPT's re-review of 032292e: the depth rule was tested on a generic pattern, not MultiWOZ's own
        base = "data/MultiWOZ_2.2"
        tmp, clone, head, _ = self._repo({f"{base}/train/dialogues_001.json": "[1]", f"{base}/dev/dialogues_002.json": "[2]",
                                          f"{base}/train/sub/dialogues_001.json": "[3]", f"{base}/dialog_acts.json": "{}",
                                          f"{base}/schema.json": "[]", f"{base}/test/dialogues_003.json.bak": "[4]"})
        entry = {"status": "pending", "files": {}}
        b._pin_clone(entry, clone, b.CLONES["multiwoz22-v9"][2], tmp / "raw/multiwoz22")
        self.assertEqual(sorted(entry["files"]), [f"{base}/dev/dialogues_002.json", f"{base}/train/dialogues_001.json"])

    def test_the_new_sources_are_in_the_lock_taskmaster_approved_and_multiwoz_pending(self):
        # the owner's v9-C decisions (24 December 2026)
        lock = json.loads(policy_gate.LOCK_PATH.read_text(encoding="utf-8"))["datasets"]
        for source, status in (("taskmaster1-v9", "approved"), ("multiwoz22-v9", "pending")):
            self.assertIn(source, b.SOURCES)
            self.assertEqual(lock[source]["status"], status)
            self.assertTrue(lock[source]["files"], source)


class GutenbergTests(unittest.TestCase):
    def test_the_header_licence_and_every_mention_of_the_name_are_removed(self):
        text = b.gutenberg_body(BOOK)
        self.assertIn("bright cold day in April", text)
        self.assertIn("counted the coins twice", text)
        self.assertNotIn("Gutenberg", text)
        self.assertNotIn("General Terms", text)
        self.assertNotIn("anyone anywhere", text)

    def test_a_file_without_the_markers_is_refused(self):
        with self.assertRaises(ValueError):
            b.gutenberg_body("Just some text with no start or end markers.")

    def test_eligibility_needs_every_person_dead_by_1955_and_english_text(self):
        ok = {"Text#": "1", "Type": "Text", "Language": "en", "Authors": "Austen, Jane, 1775-1817"}
        self.assertTrue(b.eligible(ok))
        for change in ({"Authors": "Orwell, George, 1903-1950; Someone, A., 1920-1990 [Translator]"},
                       {"Authors": "Unknown"}, {"Authors": "Doe, Jane, 1900-"}, {"Authors": ""},
                       {"Language": "fr"}, {"Language": "en; fr"}, {"Type": "Sound"}):
            with self.subTest(**change):
                self.assertFalse(b.eligible({**ok, **change}))
        self.assertTrue(b.eligible({**ok, "Authors": "Twain, Mark, 1835-1910; Doe, J., 1880-1955 [Editor]"}))

    def test_every_contributor_in_the_book_s_record_must_be_dead_by_1955(self):
        # GPT's review of 27eb5a4: the catalog's Authors field may not list every translator or editor
        def agent(year):
            death = f'<pgterms:deathdate rdf:datatype="x">{year}</pgterms:deathdate>' if year is not None else ""
            return f'<pgterms:agent rdf:about="a"><pgterms:name>N</pgterms:name>{death}</pgterms:agent>'
        def record(*roles):
            return "<rdf:RDF>" + "".join(f"<{r}>{agent(y)}</{r}>" for r, y in roles) + "</rdf:RDF>"
        self.assertTrue(b.contributors_dead_by(record(("dcterms:creator", 1817), ("marcrel:trl", 1925)))[0])
        self.assertTrue(b.contributors_dead_by(record(("dcterms:creator", -565)))[0])
        self.assertTrue(b.contributors_dead_by(record(("dcterms:creator", 1817), ("dcterms:contributor", 1900)))[0])
        for rdf in (record(("dcterms:creator", 1817), ("marcrel:trl", 1990)),
                    record(("dcterms:creator", 1817), ("marcrel:edt", None)),
                    record(("dcterms:creator", 1817)).replace("</rdf:RDF>", '<marcrel:ill rdf:resource="2009/agents/9"/></rdf:RDF>'),
                    "<rdf:RDF></rdf:RDF>",
                    # GPT's re-review of afdba40: dcterms:contributor was not read, and a person under a role
                    # the check does not know must refuse the book, not be skipped
                    record(("dcterms:creator", 1817), ("dcterms:contributor", 1990)),
                    record(("dcterms:creator", 1817), ("pgterms:unknownrole", 1990))):
            with self.subTest(rdf=rdf[:80]):
                self.assertFalse(b.contributors_dead_by(rdf)[0])

    def test_a_copyrighted_book_is_refused(self):
        self.assertTrue(b.public_domain_in_the_us('<dcterms:rights>Public domain in the USA.</dcterms:rights>'))
        self.assertFalse(b.public_domain_in_the_us('<dcterms:rights>Copyrighted. Read the copyright notice inside '
                                                   'this book for details.</dcterms:rights>'))
        self.assertFalse(b.public_domain_in_the_us('<rdf:RDF></rdf:RDF>'))

    def test_books_are_cut_into_records_of_one_group(self):
        body = "\n\n".join(f"Paragraph {i} " + "word " * 300 for i in range(20))
        records = b.book_records("1342", body)
        self.assertGreater(len(records), 1)
        self.assertEqual({r["group"] for r in records}, {"gutenberg:1342"})
        self.assertTrue(all(len(r["text"]) <= b.CHUNK for r in records))
        self.assertEqual(" ".join(" ".join(r["text"].split()) for r in records), " ".join(body.split()))


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(remove_scratch, self.tmp)
        self.raw = self.tmp / "raw"
        (self.raw / "gutenberg").mkdir(parents=True)
        oasst(self.raw / b.OASST2_FILE, [message("p", None, "prompter", Q), message("a", "p", "assistant", A),
                                         message("p2", None, "prompter", Q), message("a2", "p2", "assistant", A)])
        with gzip.open(self.raw / "abcd_v1.1.json.gz", "wt", encoding="utf-8") as f:
            json.dump({"train": [{"convo_id": 1, "original": [["customer", "Hello, my order never arrived."],
                                                               ["agent", "I am sorry, let me check that."]]}],
                       "dev": [], "test": []}, f)
        (self.raw / "gutenberg/1342.txt").write_text(BOOK, encoding="utf-8")
        (self.raw / "gutenberg/1342.rdf").write_text(RDF, encoding="utf-8")
        tm = self.raw / "taskmaster1/TM-1-2019/self-dialogs.json"
        tm.parent.mkdir(parents=True)
        tm.write_text(json.dumps([{"conversation_id": "dlg-1", "utterances": [
            {"speaker": "USER", "text": "Two large pizzas for pickup, please."},
            {"speaker": "ASSISTANT", "text": "Sure, what toppings would you like?"}]}]))
        mw = self.raw / "multiwoz22/data/MultiWOZ_2.2/train/dialogues_001.json"
        mw.parent.mkdir(parents=True)
        mw.write_text(json.dumps([{"dialogue_id": "SNG1.json", "turns": [
            {"speaker": "USER", "utterance": "I need a taxi to the station."},
            {"speaker": "SYSTEM", "utterance": "What time would you like to leave?"}]}]))
        sha = policy_gate.sha256_file
        self.lock = {"datasets": {
            "oasst2-v9": {"status": "pending", "revision": "r1", "files": {b.OASST2_FILE: sha(self.raw / b.OASST2_FILE)}},
            "abcd-v9": {"status": "pending", "revision": "c1", "files": {"abcd_v1.1.json.gz": sha(self.raw / "abcd_v1.1.json.gz")}},
            "gutenberg-v9": {"status": "pending", "revision": "catalog", "files": {"1342.txt": sha(self.raw / "gutenberg/1342.txt")},
                             "metadata": {"1342.rdf": sha(self.raw / "gutenberg/1342.rdf")}},
            "taskmaster1-v9": {"status": "pending", "revision": "t1", "files": {"TM-1-2019/self-dialogs.json": sha(tm)}},
            "multiwoz22-v9": {"status": "pending", "revision": "m1",
                              "files": {"data/MultiWOZ_2.2/train/dialogues_001.json": sha(mw)}}}}
        self.lock_path = self.tmp / "datasets.lock.json"
        self.lock_path.write_text(json.dumps(self.lock), encoding="utf-8")

    def build(self):
        with patch.object(policy_gate, "LOCK_PATH", self.lock_path):
            return b.build(self.raw, self.tmp / "out")

    def test_the_corpus_has_only_the_pinned_sources_and_no_duplicates(self):
        counts = self.build()
        rows = [json.loads(l) for l in (self.tmp / "out/corpus.records.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual({r["source"] for r in rows}, set(b.SOURCES))
        self.assertEqual(sum(r["source"] == "oasst2-v9" for r in rows), 1, "the same pair twice is kept once")
        self.assertEqual(counts["records"], {s: 1 for s in b.SOURCES})
        self.assertEqual(counts["duplicates_dropped"], 1)
        self.assertTrue(all(set(r) >= {"id", "source", "group", "text", "repeat", "source_refs"} for r in rows))
        self.assertTrue((self.tmp / "out/corpus.records.jsonl").read_bytes().isascii())
        self.assertEqual(json.loads((self.tmp / "out/counts.json").read_text())["corpus_sha256"],
                         policy_gate.sha256_file(self.tmp / "out/corpus.records.jsonl"))

    def test_the_build_and_the_lock_are_written_with_lf_on_windows_too(self):
        # break test of 4fe9b44, H6: a text-mode write with no newline argument is CRLF on Windows, so a corpus,
        # counts.json or lock written there hashed to other bytes than the committed evidence records
        with WindowsTextWrites(self.tmp) as w:
            self.build()
            with patch.object(policy_gate, "LOCK_PATH", self.tmp / "written.lock.json"):
                b._write_lock(self.lock)
        self.assertEqual((w.changed, crlf_files(self.tmp / "out"), crlf_files(self.tmp)), (0, [], []))

    def test_records_the_overlap_check_found_are_left_out(self):
        first = self.build()
        rows = [json.loads(l) for l in (self.tmp / "out/corpus.records.jsonl").read_text(encoding="utf-8").splitlines()]
        report = self.tmp / "overlap.json"
        target = next(r["id"] for r in rows if r["source"] == "abcd-v9")  # one with no duplicate to take its place
        report.write_text(json.dumps({"matches": [{"id": target, "benchmark_text": "x"}]}))
        with patch.object(policy_gate, "LOCK_PATH", self.lock_path):
            counts = b.build(self.raw, self.tmp / "out", exclude=report)
        self.assertEqual(sum(counts["records"].values()), sum(first["records"].values()) - 1)
        self.assertEqual(counts["excluded_benchmark_overlap"], [target])
        self.assertNotIn(target, (self.tmp / "out/corpus.records.jsonl").read_text(encoding="utf-8"))

    def test_a_download_that_is_not_the_locked_file_is_refused(self):
        (self.raw / "gutenberg/1342.txt").write_text(BOOK.replace("April", "March"), encoding="utf-8")
        with self.assertRaises(SystemExit) as e:
            self.build()
        self.assertIn("1342.txt", str(e.exception))

    def test_a_book_whose_record_changed_or_fails_the_rules_stops_the_build(self):
        # GPT's re-review of afdba40: the records that make a book eligible were not pinned
        path = self.raw / "gutenberg/1342.rdf"
        path.write_text(RDF.replace("1817", "1990"), encoding="utf-8")
        with self.assertRaises(SystemExit) as e:
            self.build()
        self.assertIn("1342.rdf", str(e.exception))
        self.lock["datasets"]["gutenberg-v9"]["metadata"]["1342.rdf"] = policy_gate.sha256_file(path)
        self.lock_path.write_text(json.dumps(self.lock), encoding="utf-8")
        with self.assertRaises(SystemExit) as e:  # recorded, but the person died in 1990
            self.build()
        self.assertIn("1342", str(e.exception))

    def test_a_changed_dialogue_file_is_refused(self):
        # GPT's review of 783475b: raw-file corruption after pinning was tested for the other sources only
        for name in ("taskmaster1/TM-1-2019/self-dialogs.json", "multiwoz22/data/MultiWOZ_2.2/train/dialogues_001.json"):
            with self.subTest(file=name):
                path = self.raw / name
                good = path.read_bytes()
                path.write_bytes(good.replace(b"station", b"airport").replace(b"pizzas", b"salads"))
                with self.assertRaises(SystemExit) as e:
                    self.build()
                self.assertIn(Path(name).name, str(e.exception))
                path.write_bytes(good)

    def test_a_record_id_seen_twice_stops_the_build(self):
        # GPT's review of 783475b: uniqueness was assumed; deduplication compares texts, not IDs
        name = "data/MultiWOZ_2.2/train/dialogues_001.json"
        mw = self.raw / "multiwoz22" / name
        rows = json.loads(mw.read_text())
        rows.append({"dialogue_id": "SNG1.json", "turns": [
            {"speaker": "USER", "utterance": "A different request, same ID."}, {"speaker": "SYSTEM", "utterance": "Noted."}]})
        mw.write_text(json.dumps(rows))
        self.lock["datasets"]["multiwoz22-v9"]["files"][name] = policy_gate.sha256_file(mw)
        self.lock_path.write_text(json.dumps(self.lock), encoding="utf-8")
        with self.assertRaises(SystemExit) as e:
            self.build()
        self.assertIn("multiwoz22:dialogues_001:SNG1.json", str(e.exception))

    def test_every_record_names_a_locked_file_and_dialogues_are_their_own_group(self):
        self.build()
        rows = [json.loads(l) for l in (self.tmp / "out/corpus.records.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        allowed = b.locked_refs(self.lock["datasets"])
        for r in rows:
            self.assertTrue(r["source_refs"] and set(r["source_refs"]) <= allowed[r["source"]], r["id"])
            if r["source"] in ("abcd-v9", "taskmaster1-v9", "multiwoz22-v9"):
                self.assertEqual(r["group"], r["id"])
        stray = lambda n, body: [dict(id=f"gutenberg:{n}:0", source="gutenberg-v9", group=f"gutenberg:{n}", repeat=1,
                                      source_refs=["Project Gutenberg ebook 99999"], text="x")]
        with patch.object(b, "book_records", stray), self.assertRaises(SystemExit) as e:
            self.build()
        self.assertIn("gutenberg:1342:0", str(e.exception))

    def test_each_record_names_exactly_one_locked_file_and_keeps_its_source_s_group(self):
        # GPT's re-review of 032292e: the guard accepted several references, and did not check groups itself
        self.build()
        rows = [json.loads(l) for l in (self.tmp / "out/corpus.records.jsonl").read_text(encoding="utf-8").splitlines()]
        lock = self.lock["datasets"]
        b._unique_and_locked(rows, lock)  # the records the builder writes pass
        by = {r["source"]: r for r in rows}
        tm_ref = by["taskmaster1-v9"]["source_refs"][0]
        bad = {
            "two locked files": ("taskmaster1-v9", dict(source_refs=[tm_ref, tm_ref.replace("self-dialogs", "woz-dialogs")])),
            "the same file twice": ("multiwoz22-v9", dict(source_refs=by["multiwoz22-v9"]["source_refs"] * 2)),
            "no reference": ("abcd-v9", dict(source_refs=[])),
            "a dialogue in another's group": ("abcd-v9", dict(group="abcd:2")),
            "a Taskmaster dialogue in another's group": ("taskmaster1-v9", dict(group="taskmaster1:self-dialogs:other")),
            "a MultiWOZ dialogue in another's group": ("multiwoz22-v9", dict(group="multiwoz22:x")),
            "a dialogue with no group": ("multiwoz22-v9", dict(group=None)),
            "a group missing": ("abcd-v9", "drop group"),
            "a book chunk in another book's group": ("gutenberg-v9", dict(group="gutenberg:11")),
            "a book chunk whose reference is another book": ("gutenberg-v9", dict(source_refs=["Project Gutenberg ebook 11"])),
            "an OASST2 pair outside its prompt's group": ("oasst2-v9", dict(group="oasst2:" + "0" * 64)),
            "an OASST2 record with no prompt": ("oasst2-v9", dict(text="Aidal: an answer alone\n<|end|>")),
        }
        # the other file and the other book are locked too, so only the new rules can refuse those cases
        lock = json.loads(json.dumps(lock))
        lock["taskmaster1-v9"]["files"]["TM-1-2019/woz-dialogs.json"] = "0" * 64
        lock["gutenberg-v9"]["files"]["11.txt"] = "0" * 64
        b._unique_and_locked(rows, lock)
        for case, (source, change) in bad.items():
            with self.subTest(case=case):
                record = json.loads(json.dumps(by[source]))
                if change == "drop group":
                    del record["group"]
                else:
                    record.update(change)
                with self.assertRaises(SystemExit) as e:
                    b._unique_and_locked([r for r in rows if r is not by[source]] + [record], lock)
                self.assertIn(record["id"], str(e.exception))

    def test_an_unpinned_source_is_refused(self):
        self.lock["datasets"]["abcd-v9"]["files"] = {}
        self.lock_path.write_text(json.dumps(self.lock), encoding="utf-8")
        with self.assertRaises(SystemExit) as e:
            self.build()
        self.assertIn("abcd-v9", str(e.exception))

    def test_the_builder_reads_no_benchmark_text(self):
        text = (Path(b.__file__)).read_text(encoding="utf-8")
        self.assertNotIn("eval/", text)


@unittest.skipUnless(importlib.util.find_spec("sentencepiece"), "the token count needs sentencepiece")
class TokenCountTests(unittest.TestCase):
    def test_the_count_names_its_tokenizer_and_comes_out_the_same_twice(self):
        # GPT's review of 27eb5a4: the 36.2M count had no recorded tokenizer version, settings or hash, and
        # shuffled its input
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(remove_scratch, tmp)
        rows = [dict(id=f"r{i}", source=b.SOURCES[i % 3], text=f"Line {i} about apples, pears and the market {i * 7}.")
                for i in range(3000)]
        (tmp / "corpus.records.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        runs = []
        for _ in range(2):
            (tmp / "counts.json").write_text("{}")
            runs.append(b.tokens(tmp, vocab=400))
        self.assertEqual(runs[0], runs[1])
        t = runs[0]["tokenizer"]
        self.assertEqual(t["sentencepiece"], __import__("sentencepiece").__version__)
        self.assertEqual(len(t["vocab_sha256"]), 64)
        self.assertFalse(t["settings"]["shuffle_input_sentence"])

    def test_the_count_tokenizer_reads_lf_lines_on_windows_too(self):
        # break test of 4fe9b44, H6: tokens() wrote the tokenizer's input in text mode, CRLF on Windows
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(remove_scratch, tmp)
        rows = [dict(id=f"r{i}", source=b.SOURCES[i % 3], text=f"Line {i} about apples, pears and the market {i * 7}.")
                for i in range(3000)]
        (tmp / "corpus.records.jsonl").write_bytes("".join(json.dumps(r) + "\n" for r in rows).encode("utf-8"))
        (tmp / "counts.json").write_bytes(b"{}")
        linux = b.tokens(tmp, vocab=400)
        (tmp / "counts.json").write_bytes(b"{}")
        with WindowsTextWrites(tmp) as w:
            windows = b.tokens(tmp, vocab=400)
        self.assertEqual((w.changed, crlf_files(tmp)), (0, []))
        self.assertEqual(windows, linux)


class PinTests(unittest.TestCase):
    def test_a_pinned_book_whose_copy_is_gone_and_the_mirror_refuses_stops_the_pin(self):
        # break test of d7ba0a9 (H5): the HTTPError branch took a pinned book's 404 for "not on the mirror",
        # skipped it and pinned another book in its place, so a deleted copy changed the lock's book set
        import subprocess
        import urllib.error
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(remove_scratch, tmp)
        clone = tmp / "abcd"
        (clone / "data").mkdir(parents=True)
        (clone / "data" / b.ABCD_FILE).write_bytes(b"abcd")
        subprocess.run(["git", "init", "-q", str(clone)], check=True)
        subprocess.run(["git", "-C", str(clone), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(clone), "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false",
                        "commit", "-q", "-m", "t"], check=True, env={**os.environ, "GIT_CONFIG_GLOBAL": os.devnull})
        catalog = "Text#,Type,Issued,Title,Language,Authors,Subjects,LoCC,Bookshelves\n" + "".join(
            f"{n},Text,2000-01-01,T{n},en,\"Austen, Jane, 1775-1817\",,,\n" for n in (1, 2, 3, 4))
        pd = ("<dcterms:rights>Public domain in the USA.</dcterms:rights><dcterms:creator><pgterms:agent rdf:about=\"a\">"
              "<pgterms:deathdate>1817</pgterms:deathdate></pgterms:agent></dcterms:creator>")
        gone = set()

        def get(url, dest=None):
            if "/api/datasets/" in url:
                data = json.dumps({"sha": "rev1"}).encode()
            elif url.endswith(b.OASST2_FILE):
                data = b"oasst"
            elif url == b.CATALOG:
                data = catalog.encode()
            elif url.endswith(".rdf"):
                data = pd.encode()
            elif any(url.endswith(f"pg{n}.txt") for n in gone):
                raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
            else:
                data = BOOK.encode()
            if dest:
                Path(dest).parent.mkdir(parents=True, exist_ok=True)
                Path(dest).write_bytes(data)
            return data

        raw, lock = tmp / "raw", tmp / "datasets.lock.json"
        lock.write_text(json.dumps({"datasets": {s: {"status": "pending", "files": {}} for s in b.SOURCES}}))
        with patch.object(policy_gate, "LOCK_PATH", lock), patch.object(b, "_get", get), \
                patch.object(b.time, "sleep", lambda s: None), patch.object(b.random, "Random") as rnd:
            rnd.return_value.shuffle = lambda order: order.sort(key=int)
            b.pin(raw, clone, books=2, seed=9)
            before = lock.read_bytes()
            self.assertEqual(sorted(json.loads(before)["datasets"]["gutenberg-v9"]["files"]), ["1.txt", "2.txt"])
            (raw / "gutenberg/2.txt").unlink()
            gone.add(2)
            with self.assertRaises(SystemExit) as e:
                b.pin(raw, clone, books=2, seed=9)
        self.assertIn("2.txt", str(e.exception))
        self.assertEqual(lock.read_bytes(), before)

    def test_a_book_missing_on_the_mirror_is_skipped_and_downloads_are_reused(self):
        # the first real pin stopped at book 51: one book's file was not on the mirror (HTTP 404)
        import subprocess
        import urllib.error
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(remove_scratch, tmp)
        clone = tmp / "abcd"
        (clone / "data").mkdir(parents=True)
        (clone / "data" / b.ABCD_FILE).write_bytes(b"abcd")
        subprocess.run(["git", "init", "-q", str(clone)], check=True)
        subprocess.run(["git", "-C", str(clone), "add", "-A"], check=True)  # pin reads ABCD's file from the commit
        subprocess.run(["git", "-C", str(clone), "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false",
                        "commit", "-q", "-m", "t"], check=True, env={**os.environ, "GIT_CONFIG_GLOBAL": os.devnull})
        lock = tmp / "datasets.lock.json"
        catalog = "Text#,Type,Issued,Title,Language,Authors,Subjects,LoCC,Bookshelves\n" + "".join(
            f"{n},Text,2000-01-01,T{n},en,\"Austen, Jane, 1775-1817\",,,\n" for n in (1, 2, 3))
        pd = ("<dcterms:rights>Public domain in the USA.</dcterms:rights><dcterms:creator><pgterms:agent rdf:about=\"a\">"
              "<pgterms:deathdate>1817</pgterms:deathdate></pgterms:agent></dcterms:creator>")
        served = []

        def get(url, dest=None):
            served.append(url)
            if "/api/datasets/" in url:
                data = json.dumps({"sha": "rev1"}).encode()
            elif url.endswith(b.OASST2_FILE):
                data = b"oasst"
            elif url == b.CATALOG:
                data = catalog.encode()
            elif url.endswith(".rdf"):
                data = pd.encode()
            elif url.endswith("pg1.txt"):
                raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
            else:
                data = BOOK.encode()
            if dest:
                Path(dest).parent.mkdir(parents=True, exist_ok=True)
                Path(dest).write_bytes(data)
            return data

        raw = tmp / "raw"
        (raw / "gutenberg").mkdir(parents=True)
        (raw / "gutenberg/3.txt").write_text(BOOK, encoding="utf-8")  # downloaded by an earlier, stopped pin
        (raw / "gutenberg/3.rdf").write_text(pd, encoding="utf-8")
        (raw / "pg_catalog.csv").write_text(catalog, encoding="utf-8")  # the catalog of the first pin, kept
        # GPT's re-review of afdba40: reuse means reuse of the bytes the lock recorded
        sha = policy_gate.sha256_file
        datasets = {s: {"status": "pending", "files": {}} for s in b.SOURCES}
        datasets["gutenberg-v9"].update(files={"3.txt": sha(raw / "gutenberg/3.txt")},
                                        metadata={"pg_catalog.csv": sha(raw / "pg_catalog.csv"),
                                                  "3.rdf": sha(raw / "gutenberg/3.rdf")})
        lock.write_text(json.dumps({"datasets": datasets}))
        with patch.object(policy_gate, "LOCK_PATH", lock), patch.object(b, "_get", get), \
                patch.object(b.time, "sleep", lambda s: None), patch.object(b.random, "Random") as rnd:
            rnd.return_value.shuffle = lambda order: order.sort(key=int)
            got = b.pin(raw, clone, books=2, seed=9)
        entry = json.loads(lock.read_text())["datasets"]["gutenberg-v9"]
        self.assertEqual(sorted(entry["files"]), ["2.txt", "3.txt"])
        self.assertIn("1", entry["selection"]["skipped"])
        self.assertFalse(any("pg3." in u for u in served), "an earlier download is reused, not fetched again")
        self.assertNotIn(b.CATALOG, served, "the kept catalog is reused: a new one would reshuffle the books")
        self.assertEqual(got["gutenberg-v9"], 2)
        self.assertEqual(set(entry["metadata"]), {"pg_catalog.csv", "2.rdf", "3.rdf"})

        # a kept record or catalog whose bytes are not the recorded ones is refused, not trusted
        for name, text in (("gutenberg/3.rdf", pd.replace("1817", "1816")), ("pg_catalog.csv", catalog + "\n")):
            with self.subTest(changed=name):
                original = (raw / name).read_text(encoding="utf-8")
                (raw / name).write_text(text, encoding="utf-8")
                with patch.object(policy_gate, "LOCK_PATH", lock), patch.object(b, "_get", get), \
                        patch.object(b.time, "sleep", lambda s: None), patch.object(b.random, "Random") as rnd, \
                        self.assertRaises(SystemExit) as e:
                    rnd.return_value.shuffle = lambda order: order.sort(key=int)
                    b.pin(raw, clone, books=2, seed=9)
                self.assertIn(name.split("/")[-1], str(e.exception))
                (raw / name).write_text(original, encoding="utf-8")

    def test_a_pinned_file_that_went_missing_must_come_back_with_its_recorded_bytes(self):
        # GPT's re-review of 84282f3: a pinned file deleted from disk was fetched again and its new bytes recorded,
        # so a pin could change identity silently. A recorded hash must be met by the download too.
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(remove_scratch, tmp)
        path = tmp / "1342.rdf"
        original = b"<rdf:RDF>the record as pinned</rdf:RDF>"
        recorded = __import__("hashlib").sha256(original).hexdigest()
        for served, ok in ((b"<rdf:RDF>a changed record</rdf:RDF>", False), (original, True)):
            def get(url, dest=None, served=served):
                Path(dest).write_bytes(served)
                return served
            with self.subTest(same_bytes=ok), patch.object(b, "_get", get), patch.object(b.time, "sleep", lambda s: None):
                if path.exists():
                    path.unlink()
                if ok:
                    self.assertIn("as pinned", b._kept(path, "https://example.invalid/1342.rdf", recorded))
                else:
                    with self.assertRaises(SystemExit) as e:
                        b._kept(path, "https://example.invalid/1342.rdf", recorded)
                    self.assertIn("1342.rdf", str(e.exception))
                    self.assertFalse(path.exists(), "changed bytes are not left on disk to be reused later")

    def test_pin_refuses_a_missing_catalog_record_or_book_that_comes_back_changed(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(remove_scratch, tmp)
        import subprocess
        clone = tmp / "abcd"
        (clone / "data").mkdir(parents=True)
        (clone / "data" / b.ABCD_FILE).write_bytes(b"abcd")
        subprocess.run(["git", "init", "-q", str(clone)], check=True)
        subprocess.run(["git", "-C", str(clone), "add", "-A"], check=True)  # pin reads ABCD's file from the commit
        subprocess.run(["git", "-C", str(clone), "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false",
                        "commit", "-q", "-m", "t"], check=True, env={**os.environ, "GIT_CONFIG_GLOBAL": os.devnull})
        catalog = "Text#,Type,Issued,Title,Language,Authors,Subjects,LoCC,Bookshelves\n7,Text,2000-01-01,T7,en,\"Austen, Jane, 1775-1817\",,,\n"
        pd = ("<dcterms:rights>Public domain in the USA.</dcterms:rights><dcterms:creator><pgterms:agent rdf:about=\"a\">"
              "<pgterms:deathdate>1817</pgterms:deathdate></pgterms:agent></dcterms:creator>")
        pinned = {"catalog": catalog, "rdf": pd, "txt": BOOK}
        raw = tmp / "raw"
        (raw / "gutenberg").mkdir(parents=True)
        files = {"catalog": raw / "pg_catalog.csv", "rdf": raw / "gutenberg/7.rdf", "txt": raw / "gutenberg/7.txt"}
        for k, f in files.items():
            f.write_text(pinned[k], encoding="utf-8")
        sha = policy_gate.sha256_file
        datasets = {s: {"status": "pending", "files": {}} for s in b.SOURCES}
        datasets["gutenberg-v9"].update(files={"7.txt": sha(files["txt"])},
                                        metadata={"pg_catalog.csv": sha(files["catalog"]), "7.rdf": sha(files["rdf"])})
        lock = tmp / "datasets.lock.json"
        lock.write_text(json.dumps({"datasets": datasets}))
        for gone in ("catalog", "rdf", "txt"):
            changed = dict(pinned)
            changed[gone] = pinned[gone] + ("\n8,Text,2000-01-01,T8,en,\"Doe, J., 1800-1850\",,,\n" if gone == "catalog" else " ")

            def get(url, dest=None, changed=changed):
                if "/api/datasets/" in url:
                    data = json.dumps({"sha": "rev1"}).encode()
                elif url.endswith(b.OASST2_FILE):
                    data = b"oasst"
                else:
                    data = changed["catalog" if url == b.CATALOG else "rdf" if url.endswith(".rdf") else "txt"].encode()
                if dest:
                    Path(dest).write_bytes(data)
                return data

            with self.subTest(missing=gone):
                files[gone].unlink()
                before = lock.read_text()
                with patch.object(policy_gate, "LOCK_PATH", lock), patch.object(b, "_get", get), \
                        patch.object(b.time, "sleep", lambda s: None), self.assertRaises(SystemExit) as e:
                    b.pin(raw, clone, books=1, seed=9)
                self.assertIn(files[gone].name, str(e.exception))
                self.assertEqual(lock.read_text(), before, "the lock keeps the pinned hashes")
                files[gone].write_text(pinned[gone], encoding="utf-8")

    def test_pinned_oasst2_and_abcd_are_not_replaced_by_newer_versions(self):
        # the same class as GPT's re-review of 84282f3: pin asked for OASST2's latest revision and copied ABCD
        # from whatever commit the clone was at, so a newer upstream version would have been recorded silently
        import subprocess
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(remove_scratch, tmp)
        clone = tmp / "abcd"
        (clone / "data").mkdir(parents=True)
        (clone / "data" / b.ABCD_FILE).write_bytes(b"abcd")
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull}
        subprocess.run(["git", "init", "-q", str(clone)], check=True)
        git = ["git", "-C", str(clone), "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false"]
        subprocess.run(git + ["add", "-A"], check=True, env=env)
        subprocess.run(git + ["commit", "-q", "-m", "t"], check=True, env=env)
        head = subprocess.check_output(["git", "-C", str(clone), "rev-parse", "HEAD"], text=True).strip()
        raw = tmp / "raw"
        raw.mkdir()
        sha = __import__("hashlib").sha256
        datasets = {s: {"status": "pending", "files": {}} for s in b.SOURCES}
        datasets["oasst2-v9"].update(revision="rev1", files={b.OASST2_FILE: sha(b"oasst").hexdigest()})
        datasets["abcd-v9"].update(revision=head, files={b.ABCD_FILE: sha(b"abcd").hexdigest()})
        lock = tmp / "datasets.lock.json"
        lock.write_text(json.dumps({"datasets": datasets}))
        asked = []

        stop = SystemExit("gutenberg reached")

        def get(url, dest=None, oasst=b"oasst"):
            asked.append(url)
            if url == b.CATALOG:
                raise stop
            data = json.dumps({"sha": "rev2"}).encode() if "/api/datasets/" in url else oasst
            if dest:
                Path(dest).write_bytes(data)
            return data

        quiet = patch.object(b.time, "sleep", lambda s: None)
        with patch.object(policy_gate, "LOCK_PATH", lock), patch.object(b, "_get", get), quiet, \
                self.assertRaises(SystemExit) as e:
            b.pin(raw, clone, books=1, seed=9)
        self.assertEqual(str(e.exception), "gutenberg reached", "the pinned versions are accepted")
        self.assertFalse(any("/api/datasets/" in u for u in asked), "no lookup of a newer revision")
        self.assertTrue(any("/resolve/rev1/" in u for u in asked), "OASST2 is fetched at its pinned revision")
        data = clone / "data" / b.ABCD_FILE
        # GPT's review of 5a99ffd: the lock must stay byte-identical after each refusal, and ABCD's file must be
        # checked even when the clone is at the pinned commit
        for name, change in (("OASST2", "oasst"), ("ABCD file at the pinned commit", "abcd-file"),
                             ("ABCD newer commit", "abcd-commit")):
            with self.subTest(changed=name):
                if change == "oasst":
                    (raw / b.OASST2_FILE).unlink()  # gone, and fetched again as other bytes
                    getter = lambda url, dest=None: get(url, dest, oasst=b"other bytes")
                elif change == "abcd-file":
                    # the commit's bytes are read, so the lock recording other bytes for that commit is refused
                    pinned = json.loads(lock.read_text())
                    pinned["datasets"]["abcd-v9"]["files"][b.ABCD_FILE] = sha(b"other bytes").hexdigest()
                    lock.write_text(json.dumps(pinned))
                    getter = get
                else:
                    data.write_bytes(b"abcd")
                    subprocess.run(git + ["commit", "-q", "--allow-empty", "-m", "newer"], check=True, env=env)
                    getter = get
                before = lock.read_bytes()
                with patch.object(policy_gate, "LOCK_PATH", lock), patch.object(b, "_get", getter), quiet, \
                        self.assertRaises(SystemExit) as e:
                    b.pin(raw, clone, books=1, seed=9)
                self.assertNotEqual(str(e.exception), "gutenberg reached")
                self.assertEqual(lock.read_bytes(), before, "the lock keeps the pinned versions")
                if change == "abcd-file":
                    self.assertIn("not the pinned file", str(e.exception))
                    self.assertEqual(data.read_bytes(), b"abcd")
                    lock.write_text(json.dumps({"datasets": datasets}))
                if change == "oasst":
                    (raw / b.OASST2_FILE).write_bytes(b"oasst")

    def test_a_refused_dialogue_source_leaves_the_lock_byte_identical(self):
        # GPT's review of 783475b: the helper kept its entry, but a failed multi-source pin was not tested
        import subprocess
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(remove_scratch, tmp)
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull}

        def repo(name, files):
            clone = tmp / name
            for f, data in files.items():
                (clone / f).parent.mkdir(parents=True, exist_ok=True)
                (clone / f).write_bytes(data)
            git = ["git", "-C", str(clone), "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false"]
            subprocess.run(["git", "init", "-q", str(clone)], check=True)
            subprocess.run(git + ["add", "-A"], check=True, env=env)
            subprocess.run(git + ["commit", "-q", "-m", "t"], check=True, env=env)
            return clone, git
        abcd, _ = repo("abcd", {f"data/{b.ABCD_FILE}": b"abcd"})
        tm, _ = repo("tm", {"TM-1-2019/self-dialogs.json": b"[]", "TM-1-2019/woz-dialogs.json": b"[]"})
        mw, mw_git = repo("mw", {"data/MultiWOZ_2.2/train/dialogues_001.json": b"[]"})
        raw = tmp / "raw"
        raw.mkdir()
        (raw / b.OASST2_FILE).write_bytes(b"oasst")
        sha = lambda data: __import__("hashlib").sha256(data).hexdigest()
        head = lambda c: subprocess.check_output(["git", "-C", str(c), "rev-parse", "HEAD"], text=True).strip()
        datasets = {s: {"status": "pending", "files": {}} for s in b.SOURCES}
        datasets["oasst2-v9"].update(revision="rev1", files={b.OASST2_FILE: sha(b"oasst")})
        datasets["abcd-v9"].update(revision=head(abcd), files={b.ABCD_FILE: sha(b"abcd")})
        lock = tmp / "datasets.lock.json"
        lock.write_text(json.dumps({"datasets": datasets}))
        stop = SystemExit("gutenberg reached")

        def get(url, dest=None):
            if url == b.CATALOG:
                raise stop
            raise AssertionError(f"no download expected: {url}")
        clones = {"taskmaster1-v9": tm, "multiwoz22-v9": mw}
        args = dict(books=1, seed=9, clones=clones)
        with patch.object(policy_gate, "LOCK_PATH", lock), patch.object(b, "_get", get), self.assertRaises(SystemExit) as e:
            b.pin(raw, abcd, **args)
        self.assertEqual(str(e.exception), "gutenberg reached")
        # record the two dialogue sources as a finished pin would have, then move MultiWOZ to a newer commit
        datasets["taskmaster1-v9"].update(revision=head(tm), files={"TM-1-2019/self-dialogs.json": sha(b"[]"),
                                                                    "TM-1-2019/woz-dialogs.json": sha(b"[]")})
        datasets["multiwoz22-v9"].update(revision=head(mw), files={"data/MultiWOZ_2.2/train/dialogues_001.json": sha(b"[]")})
        lock.write_text(json.dumps({"datasets": datasets}))
        self.assertFalse((raw / b.ABCD_FILE).exists(), "the refused first pin wrote no copy")
        (raw / b.ABCD_FILE).write_bytes(b"abcd")  # the copies a finished pin leaves
        (raw / "multiwoz22/data/MultiWOZ_2.2/train").mkdir(parents=True)
        (raw / "multiwoz22/data/MultiWOZ_2.2/train/dialogues_001.json").write_bytes(b"[]")
        before = lock.read_bytes()
        (mw / "data/MultiWOZ_2.2/train/dialogues_001.json").write_bytes(b"[1]")
        subprocess.run(mw_git + ["commit", "-q", "-am", "newer"], check=True, env=env)
        (abcd / "data" / b.ABCD_FILE).write_bytes(b"abcd, edited but not committed")
        with patch.object(policy_gate, "LOCK_PATH", lock), patch.object(b, "_get", get), self.assertRaises(SystemExit) as e:
            b.pin(raw, abcd, **args)
        self.assertIn("pinned commit", str(e.exception))
        self.assertEqual(lock.read_bytes(), before, "the lock is byte-identical after the refusal")
        self.assertEqual((raw / b.ABCD_FILE).read_bytes(), b"abcd", "ABCD comes from the commit, not the working tree")
        self.assertEqual((raw / "multiwoz22/data/MultiWOZ_2.2/train/dialogues_001.json").read_bytes(), b"[]")

    def test_a_refusal_anywhere_in_the_pin_writes_no_source_copy(self):
        # GPT's re-review of 032292e: ABCD and Taskmaster were written before MultiWOZ, or Gutenberg, refused
        import subprocess
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(remove_scratch, tmp)
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull}

        def repo(name, files):
            clone = tmp / name
            for f, data in files.items():
                (clone / f).parent.mkdir(parents=True, exist_ok=True)
                (clone / f).write_bytes(data)
            git = ["git", "-C", str(clone), "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false"]
            subprocess.run(["git", "init", "-q", str(clone)], check=True)
            subprocess.run(git + ["add", "-A"], check=True, env=env)
            subprocess.run(git + ["commit", "-q", "-m", "t"], check=True, env=env)
            return clone, git
        tm_files = {"TM-1-2019/self-dialogs.json": b"[]", "TM-1-2019/woz-dialogs.json": b"[]"}
        mw_name = "data/MultiWOZ_2.2/train/dialogues_001.json"
        abcd, _ = repo("abcd", {f"data/{b.ABCD_FILE}": b"abcd"})
        tm, _ = repo("tm", tm_files)
        mw, mw_git = repo("mw", {mw_name: b"[]"})
        head = lambda c: subprocess.check_output(["git", "-C", str(c), "rev-parse", "HEAD"], text=True).strip()
        sha = lambda data: __import__("hashlib").sha256(data).hexdigest()
        raw = tmp / "raw"
        copies = {raw / b.OASST2_FILE: b"oasst", raw / b.ABCD_FILE: b"abcd", raw / "multiwoz22" / mw_name: b"[]",
                  **{raw / "taskmaster1" / n: d for n, d in tm_files.items()}}
        for path, data in copies.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            os.utime(path, ns=(1_000_000_000_000_000_000, 1_000_000_000_000_000_000))  # an old, known time
        datasets = {s: {"status": "pending", "files": {}} for s in b.SOURCES}
        datasets["oasst2-v9"].update(revision="rev1", files={b.OASST2_FILE: sha(b"oasst")})
        datasets["abcd-v9"].update(revision=head(abcd), files={b.ABCD_FILE: sha(b"abcd")})
        datasets["taskmaster1-v9"].update(revision=head(tm), files={n: sha(d) for n, d in tm_files.items()})
        datasets["multiwoz22-v9"].update(revision=head(mw), files={mw_name: sha(b"[]")})
        lock = tmp / "datasets.lock.json"
        clones = {"taskmaster1-v9": tm, "multiwoz22-v9": mw}

        def snapshot():
            files = [lock] + sorted(p for p in raw.rglob("*") if p.is_file())
            return {str(p.relative_to(tmp)): (p.read_bytes(), p.stat().st_mtime_ns) for p in files}

        def catalog_fails(url, dest=None):
            if url == b.CATALOG:
                raise SystemExit("Stop: the catalog")
            raise AssertionError(f"no download expected: {url}")

        def no_download(url, dest=None):
            raise AssertionError(f"no download expected: {url}")
        cases = {"MultiWOZ at a newer commit": no_download, "Gutenberg refuses after every clone passed": catalog_fails}
        for case, get in cases.items():
            with self.subTest(case=case):
                lock.write_text(json.dumps({"datasets": datasets}))
                if case == "MultiWOZ at a newer commit":
                    (mw / mw_name).write_bytes(b"[1]")
                    subprocess.run(mw_git + ["commit", "-q", "-am", "newer"], check=True, env=env)
                else:  # back to the pinned commit, so every clone passes and the catalog is what refuses
                    subprocess.run(mw_git + ["checkout", "-q", datasets["multiwoz22-v9"]["revision"]], check=True, env=env)
                before = snapshot()
                with patch.object(policy_gate, "LOCK_PATH", lock), patch.object(b, "_get", get), \
                        patch.object(b.time, "sleep", lambda s: None), self.assertRaises(SystemExit):
                    b.pin(raw, abcd, books=1, seed=9, clones=clones)
                self.assertEqual(snapshot(), before, "the lock and every copy keep their bytes and times; no file is added")

    def test_a_kept_record_with_no_recorded_hash_is_fetched_again(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(remove_scratch, tmp)
        raw = tmp / "raw"
        (raw / "gutenberg").mkdir(parents=True)
        (raw / "gutenberg/5.rdf").write_text("<dcterms:rights>Public domain in the USA.</dcterms:rights>", encoding="utf-8")
        fresh = ("<dcterms:rights>Public domain in the USA.</dcterms:rights><dcterms:creator><pgterms:agent rdf:about=\"a\">"
                 "<pgterms:deathdate>1990</pgterms:deathdate></pgterms:agent></dcterms:creator>")
        served = []

        def get(url, dest=None):
            served.append(url)
            Path(dest).write_text(fresh, encoding="utf-8")
            return fresh.encode()

        with patch.object(b, "_get", get), patch.object(b.time, "sleep", lambda s: None):
            text = b._kept(raw / "gutenberg/5.rdf", b.MIRROR.format(n=5, ext="rdf"), None)
        self.assertEqual(len(served), 1)
        self.assertIn("1990", text)


class NoticeTests(unittest.TestCase):
    def test_the_data_notice_credits_every_v9_source_with_its_licence_and_changes(self):
        # GPT's review of 783475b: CC BY 4.0 needs a credit that ships with the model, with the source, the
        # licence and the changes made; a credit string in the lock is not that
        notice = (Path(b.__file__).with_name("DATA_NOTICE.md")).read_text(encoding="utf-8")
        lock = json.loads(policy_gate.LOCK_PATH.read_text(encoding="utf-8"))["datasets"]
        for source in b.SOURCES:
            with self.subTest(source=source):
                self.assertIn(f"`{source}`", notice)
                if lock[source].get("revision"):
                    self.assertIn(lock[source]["revision"].removeprefix("catalog sha256 ")[:12], notice)
        self.assertIn(lock["taskmaster1-v9"]["credit"], notice)
        self.assertIn("https://creativecommons.org/licenses/by/4.0/", notice)
        self.assertIn("https://github.com/google-research-datasets/Taskmaster", notice)
        self.assertIn("Changes made", notice)
        # GPT's re-review of 032292e: speaker labels and end markers are added, so "nothing is added" was untrue
        self.assertNotIn("Nothing is rewritten, translated or added", notice)
        self.assertIn("<|end|>", notice)


class EvidenceTests(unittest.TestCase):
    def test_the_committed_counts_belong_to_the_current_lock_and_the_exclusions_hold_no_benchmark_text(self):
        # GPT's re-review of afdba40: HANDOFF.md's figures could not be checked from the repository
        here = Path(b.__file__).resolve().parent / "v9-english"
        counts = json.loads((here / "counts.json").read_text(encoding="utf-8"))
        self.assertEqual(counts["lock_sha256"], policy_gate.sha256_file(policy_gate.LOCK_PATH),
                         "the lock changed: build again and commit counts.json and overlap.json")
        self.assertEqual(counts["tokens"]["tokenizer"]["corpus_sha256"], counts["corpus_sha256"])
        overlap = json.loads((here / "overlap.json").read_text(encoding="utf-8"))
        self.assertEqual(overlap["overlapping_records"], 0)
        excluded = json.loads((here / "excluded.json").read_text(encoding="utf-8"))["matches"]
        self.assertEqual(sorted(m["id"] for m in excluded), sorted(counts["excluded_benchmark_overlap"]))
        self.assertTrue(all(set(m) == {"id"} for m in excluded))

    def test_the_privacy_review_covers_every_record_the_filter_dropped_and_names_no_text(self):
        here = Path(b.__file__).resolve().parent / "v9-english"
        counts = json.loads((here / "counts.json").read_text(encoding="utf-8"))
        review = json.loads((here / "oasst2-privacy-review.json").read_text(encoding="utf-8"))
        oasst2 = [d for d in counts["privacy_dropped"] if d["id"].startswith("oasst2:")]  # Taskmaster's are listed too
        self.assertEqual([d["id"] for d in review["dropped"]], [d["id"] for d in oasst2])
        self.assertEqual([d["filter"] for d in review["dropped"]], [d["categories"] for d in oasst2])
        self.assertEqual(len(review["kept_sample"]["ids"]), 500)
        self.assertFalse(set(review["kept_sample"]["ids"]) & {d["id"] for d in review["dropped"]})
        for d in review["dropped"]:
            self.assertEqual(set(d), {"id", "filter", "verdict"})
        self.assertEqual(review["corpus"]["kept"], counts["records"]["oasst2-v9"])

    def test_every_address_the_taskmaster_check_names_is_dropped_by_the_committed_builds(self):
        # break test of 4fe9b44, H9: verify_v9_evidence.py makes the five build outputs again, not the privacy
        # checks, and no test read taskmaster1-privacy-check.json; its "It drops the 111" is now tied to the counts
        here = Path(b.__file__).resolve().parent / "v9-english"
        check = json.loads((here / "taskmaster1-privacy-check.json").read_text(encoding="utf-8"))
        ids = [a["id"] for a in check["customer_location_addresses"]]
        self.assertTrue(ids)
        for name in ("counts.json", "counts-approved.json"):
            counts = json.loads((here / name).read_text(encoding="utf-8"))
            dropped = {d["id"]: d["categories"] for d in counts["privacy_dropped"]}
            self.assertEqual([i for i in ids if "address" not in dropped.get(i, ())], [], name)

    def test_each_committed_overlap_report_checked_the_corpus_its_counts_describe(self):
        # GPT's review of 7400692: tie the overlap evidence to a build
        here = Path(b.__file__).resolve().parent / "v9-english"
        for counts_name, overlap_name in (("counts.json", "overlap.json"), ("counts-approved.json", "overlap-approved.json")):
            with self.subTest(overlap_name):
                counts = json.loads((here / counts_name).read_text(encoding="utf-8"))
                overlap = json.loads((here / overlap_name).read_text(encoding="utf-8"))
                self.assertEqual(overlap["corpus_sha256"], counts["corpus_sha256"])
                self.assertEqual(overlap["corpus_records"], sum(counts["records"].values()))
                self.assertEqual(overlap["overlapping_records"], 0)
                self.assertEqual(counts["lock_sha256"], policy_gate.sha256_file(policy_gate.LOCK_PATH))

    def test_the_data_notice_states_the_stock_phrase_exception_to_the_near_duplicate_rule(self):
        # break test of d7ba0a9 (H7): runs found in more than COMMON records are not counted, which the notice
        # did not say, so two near-identical dialogues of stock text could go to different sides unannounced
        notice = (Path(b.__file__).with_name("DATA_NOTICE.md")).read_text(encoding="utf-8")
        line = next(l for l in notice.splitlines() if "near-duplicates" in l)
        self.assertIn(f"more than {b.COMMON} records", line)

    def test_the_arms_docstring_says_what_the_default_budget_makes_them_depend_on(self):
        # break test of d7ba0a9 (H6): with the default budget an arm changes with the other mixes, so "the same
        # arms, whatever the other mixes are" held only for a given budget
        recs = [dict(id=f"tm:{i}", source="taskmaster1-v9", group=f"tm:{i}", text=" ".join(f"w{i}x{j}" for j in range(20)))
                for i in range(50)]
        recs += [dict(id=f"gb:{k}:{j}", source="gutenberg-v9", group=f"gb:{k}",
                      text=" ".join(f"b{k}y{j}z{n}" for n in range(50))) for k in range(40) for j in range(40)]
        count = lambda r: len(r["text"].split())
        ids = lambda got: [r["id"] for r in got["arms"]["80-20"]]
        both, alone = ((0.8, 0.2), (0.6, 0.4)), ((0.8, 0.2),)
        self.assertNotEqual(ids(b.sample_arms(recs, count, mixes=both)), ids(b.sample_arms(recs, count, mixes=alone)))
        self.assertEqual(ids(b.sample_arms(recs, count, mixes=both, budget=1000)),
                         ids(b.sample_arms(recs, count, mixes=alone, budget=1000)))
        doc = " ".join(b.sample_arms.__doc__.split())
        self.assertNotIn("whatever the other mixes are.", doc)
        self.assertIn("the same arms for the same budget", doc)

    def test_each_doc_on_the_arms_gives_the_target_budget_and_the_actual_totals(self):
        # GPT's review of 3cf52de: the docs said the totals differ without printing them
        here = Path(b.__file__).resolve().parent
        arms = json.loads((here / "v9-english/arms.json").read_text(encoding="utf-8"))
        numbers = [f"{arms['budget_tokens']:,}", f"{arms['arm_total_spread']:,}"]
        for arm in arms["arms"].values():
            numbers += [f"{arm['tokens']['total']:,}", f"+{arm['over_budget']:,}"]
        for doc in (here / "DATA_NOTICE.md", here / "README.md", here.parent / "POLICY.md", here.parent / "HANDOFF.md"):
            text = doc.read_text(encoding="utf-8")
            for number in numbers:
                with self.subTest(doc=doc.name, number=number):
                    self.assertIn(number, text)

    def test_the_committed_arms_come_from_a_build_of_the_approved_sources_only(self):
        # the v9-C first experiment (decision 6): its arms are drawn from what the lock approves
        here = Path(b.__file__).resolve().parent / "v9-english"
        counts = json.loads((here / "counts-approved.json").read_text(encoding="utf-8"))
        arms = json.loads((here / "arms.json").read_text(encoding="utf-8"))
        lock = json.loads(policy_gate.LOCK_PATH.read_text(encoding="utf-8"))["datasets"]
        self.assertEqual(counts["lock_sha256"], policy_gate.sha256_file(policy_gate.LOCK_PATH))
        self.assertEqual(counts["sources"], [s for s in b.SOURCES if lock[s]["status"] == "approved"])
        self.assertEqual(arms["corpus_sha256"], counts["corpus_sha256"])
        self.assertEqual(arms["count_tokenizer"]["vocab_sha256"], counts["tokens"]["tokenizer"]["vocab_sha256"])
        self.assertEqual(sorted(arms["files"]), ["arm-60-40.records.jsonl", "arm-80-20.records.jsonl",
                                                 "holdout.records.jsonl"])
        self.assertEqual(arms["holdout_fraction"], 0.2)
        for name, share in (("80-20", 0.2), ("60-40", 0.4)):
            self.assertAlmostEqual(arms["arms"][name]["dialogue_share"], share, delta=0.01)
            self.assertGreaterEqual(arms["arms"][name]["tokens"]["total"], arms["budget_tokens"])
        # the report adds up, and the build it came from was checked for overlap and counted on its own corpus
        self.assertEqual(counts["tokens"]["tokenizer"]["corpus_sha256"], counts["corpus_sha256"])
        dialogue = [s for s in counts["sources"] if s != b.BOOKS]
        for s in dialogue:
            self.assertEqual(arms["dialogue_tokens"][s], counts["tokens"][s])
            self.assertEqual(arms["holdout"]["tokens"][s] + arms["dialogue_tokens_outside_holdout"][s],
                             arms["dialogue_tokens"][s])
        self.assertEqual(arms["book_tokens"], counts["tokens"][b.BOOKS])
        self.assertEqual(arms["budget_tokens"],
                         round(sum(arms["dialogue_tokens_outside_holdout"].values()) / max(m[1] for m in b.MIXES)))
        self.assertIn("10-word runs", arms["holdout"]["unit_rule"])  # sampled with the near-duplicate rule
        totals = [arm["tokens"]["total"] for arm in arms["arms"].values()]
        self.assertEqual(arms["arm_total_spread"], max(totals) - min(totals))
        overlap = json.loads((here / "overlap-approved.json").read_text(encoding="utf-8"))
        self.assertEqual(overlap["overlapping_records"], 0)


class PrivacyFilterTests(unittest.TestCase):
    """The v9-C decision on OASST2 (24 December 2026): drop every record holding an email address, a phone
    number, a URL, an IP address or an ID-like number before OASST2 can be approved."""

    def test_code_is_what_markdown_reads_as_code_not_a_backtick_apostrophe_or_a_stray_fence(self):
        # break test of d7ba0a9 (H3): `it`s ... isn`t` was read as inline code, and ``` in mid-line with no closing
        # run as a fence to the end of the text, so the domain between them was not looked for
        for text in ("it`s nice, visit acme.io, isn`t it", "a ``` b visit acme.io ok", "Type ``` then visit acme.io.",
                     "Here:\n    ```\nvisit acme.io\n"):  # four spaces: an indented line, not a fence
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text), ["url"])
        for text in ("Run `make.py` and `x.run()`.", "```python\nimport os.path\nx = a.io\n```",
                     "Use ```x = a.io``` here.", "Steps:\n   ```py\nfrom a.io import b\n```", "```py\nunclosed.io = 1"):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text), [])

    def test_a_domain_or_email_with_letters_beyond_ascii_is_found(self):
        # break test of d7ba0a9 (H4): labels were ASCII only, so an internationalised name was not seen at all
        for text, kind in (("mail anna@m\u00fcnchen.de", "email"), ("visit m\u00fcnchen.de", "url"),
                           ("visit caf\u00e9.fr today", "url"), ("visit example.\u0440\u0444", "url"),
                           ("write to \u0438\u0432\u0430\u043d@\u043f\u0440\u0438\u043c\u0435\u0440.\u0440\u0444", "email"),
                           ("see xn--mnchen-3ya.de", "url")):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(b.clean(text)), [kind])
        for text in ("Le caf\u00e9 \u00e9tait ferm\u00e9. Na\u00efve.", "Use my_file.py and na\u00efve_bayes.py here.",
                     "\u00c9t\u00e9 2024: 30\u00b0C."):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(b.clean(text)), [])

    def test_a_phone_number_with_an_extension_unicode_dashes_or_underscores_is_found(self):
        # break test of d7ba0a9 (H2): a letter or an underscore touching the number, or en dashes, hid it
        for text in ("Call me at (555) 123-4567x89", "my cell 555-123-4567ext.12", "my cell 555-123-4567 ext. 12",
                     "phone 555_123_4567", "Call: 555\u2013123\u20134567", "Mob.0412345678",
                     "call 555\u2011123\u20114567"):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(b.clean(text)), ["phone"])
        for text in ("It ran from 1990\u20132000 and then stopped.", "The ratio was 3.1415926535 in the end.",
                     "Call the function test_123_456_7890() first.", "Version 2.0412345678 is out.",
                     "Call me, the score was 12\u201310 and then 3\u20131."):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(b.clean(text)), [])

    def test_the_build_filters_each_pair_as_written_with_its_line_breaks(self):
        # break test of d7ba0a9 (H1): oasst2_pairs filtered the clean()ed text, all on one line, so the rules
        # for config values and for server_name over lines never matched in a build
        replies = ("Put this in the config:\n```ini\nhost = db.acme.io\n```\nthen restart the service.",
                   "Use this file:\n```yaml\nhost: db.acme.io # prod\n```\nand reload it.",
                   "Set it up:\n```nginx\nserver_name localhost\n            db.acme.io;\n```\nand reload nginx.")
        for i, reply in enumerate(replies):
            with self.subTest(reply=reply), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "o.jsonl.gz"
                human = dict(lang="en", synthetic=False, deleted=False, review_result=True)
                rows = [dict(message_id="q", parent_id=None, role="prompter", text="How do I point my service at "
                             "the database host?", **human),
                        dict(message_id=f"a{i}", parent_id="q", role="assistant", rank=0, text=reply, **human)]
                with gzip.open(path, "wt", encoding="utf-8") as f:
                    f.write("".join(json.dumps(r) + "\n" for r in rows))
                dropped = []
                self.assertEqual(list(b.oasst2_pairs(path, dropped=dropped)), [])
                self.assertEqual(dropped, [(f"a{i}", ["url"])])

    def test_each_kind_of_personal_data_is_found(self):
        cases = {"email": ["Write to jane.doe+news@example.co.uk tomorrow.", "Mail ME@MAIL.COM please."],
                 "phone": ["Call me on +1 (555) 123-4567 after six.", "My number is 555-123-4567.",
                           "Ring 07700 900123 or 020 7946 0958.", "Phone +44 20 7946 0958."],
                 "url": ["See https://example.org/a?b=c for details.", "Go to www.example.com now.",
                         "It is on example.com/page and nowhere else.", "Visit mysite.net today.",
                         "ftp://files.example.org/x"],
                 "ip": ["The server is at 192.168.0.12 on the LAN.", "Try 2001:0db8:85a3:0000:0000:8a2e:0370:7334.",
                        "Ping fe80::1ff:fe23:4567:890a now."],
                 "id": ["My SSN is 123-45-6789.", "Account 12345678901 is overdrawn.",
                        "Card 4111 1111 1111 1111 was declined.", "Order number 987654321."]}
        for kind, texts in cases.items():
            for text in texts:
                with self.subTest(text=text):
                    self.assertIn(kind, b.private_data(text))

    def test_ordinary_numbers_and_words_are_not_personal_data(self):
        for text in ("In 2023 the price rose from 1,250 to 3,400 dollars.", "Python 3.11 came out in 2022.",
                     "Pi is about 3.14159265358979, and e is 2.71828182845.", "The meeting is on 2023-11-05.",
                     "Call me at noon, e.g. at 12:30 or 10:30:45.", "x = 1234 5678", "Version 1.2.3 fixed it.",
                     "Use std::vector in C++ and os.path in Python.", "The U.S. and the U.K. signed it.",
                     "Between 1914-1918 the war went on.", "Score: 3-2, then 10-7.", "Read chapter 12.3.4."):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text), [])

    def test_any_icann_top_level_domain_and_shorter_phone_numbers_are_found(self):
        # GPT's review of 7400692: a fixed list of 21 suffixes missed .me, .mil, .museum, .online, .technology,
        # .travel and the rest, and phones under 9 digits passed
        cases = {"url": ["My blog is janedoe.online now.", "See defense.mil for that.", "The louvre.museum site.",
                         "Book at trips.travel today.", "Try mysite.me instead.", "Visit acme.technology.",
                         "It is at easa.europa.eu."],
                 "phone": ["Call me on 555-1234 tonight.", "My mobile is 8123 4567.", "Text me at 8123-4567.",
                           "Reach me on +45 3312 3456.", "Ring (020) 79460."]}
        for kind, texts in cases.items():
            for text in texts:
                with self.subTest(text=text):
                    self.assertIn(kind, b.private_data(text))

    def test_a_word_naming_a_phone_marks_an_unseparated_seven_or_eight_digit_number(self):
        # Codex's review of ff27851 (1): a 7- or 8-digit run with no separator was never a phone, whatever came before
        for text in ("My phone number is 5551234.", "My cell is 55512345.", "Text me at 5551234 tonight.",
                     "Fax: 5551234", "Tel. 55512345", "my number is 5551234", "Contact number 5551234.",
                     "Call me on 5551234 after six.",
                     # the same class nearby: other words that name a phone, separated or not
                     "You can reach me on 5551234.", "Contact me at 55512345.", "Her number is 5551234.",
                     "my cellphone is 5551234", "my cellphone is 555-1234", "My smartphone: 555 1234",
                     "Our landline is 555-1234."):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text), ["phone"])
        # no separator, so the digits alone say nothing: "number" alone, a count, a date or no word stays a number
        for text in ("The number of visitors was 2500000 last year.", "Call me about the order of 20231105.",
                     "x = 12345678", "It sold 5551234 copies.", "Its confirmation number is 5551234.",
                     "Phone sales rose from 2019.5 to 2023.75.", "We hope to reach 2500000 users.",
                     "Contact 1500000 customers a year.", "The microphone cost 1250000 won."):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text), [])

    def test_an_eight_group_ipv6_address_of_hex_letters_only_is_found_and_a_code_name_is_not(self):
        # Codex's review of ff27851 (3): the rule for a::b dropped every match with no digit, a whole address too
        for text in ("fdab:cdef:beef:cafe:face:dead:abcd:beef", "Ping FDAB:CDEF:BEEF:CAFE:FACE:DEAD:ABCD:BEEF now.",
                     "It is [fdab:cdef:beef:cafe:face:dead:abcd:beef]:443 here.",
                     "fdab:cdef:beef::face:dead:abcd:beef", "Try fdab:cdef::beef."):  # compressed, with a single colon
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text), ["ip"])
        for text in ("Use a::b here.", "Call Abc::Def in C++.", "x = cafe::bead", "Then dead::beef::face runs."):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text), [])

    def test_an_ipv6_address_that_starts_with_two_colons_is_found(self):
        # Codex's review of 5a6c7e7: the compressed form needed a group before ::, so an IPv4-mapped address written
        # in hexadecimal (::ffff:c000:201) was no address, and a Taskmaster-1 dialogue that gave one was kept
        for text in ("My IP address is ::ffff:c000:201.", "::ffff:c000:201", "It is [::ffff:c0a8:10c]:443 here.",
                     "Ping ::ffff:192.0.2.1 now.", "Try ::ffff:cafe:beef."):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text), ["ip"])
        # a single group after :: is not taken for one: a[::2] is a Python slice (and ::1, the loopback, is no one's)
        for text in ("Take a[::2] in Python.", "Reverse it with s[::-1].", "Use ::std::vector here.", "x[::10]"):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text), [])
        turn = lambda u, a: [{"speaker": "USER", "text": u}, {"speaker": "ASSISTANT", "text": a}]
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([
                {"conversation_id": "ip", "utterances": turn("My IP address is ::ffff:c000:201.", "Thanks, checking.")},
                {"conversation_id": "ok", "utterances": turn("Two tickets, please.", "Done.")}]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual([k[0] for k in kept], ["ok"])
        self.assertEqual(dropped, [("ip", ["ip"])])

    def test_code_list_numbers_years_and_dates_are_not_domains_or_phones(self):
        for text in ("```python\nself.name = item.id\nplt.show()\napp.run()\n```", "Call `asyncio.run()` there.",
                     "Steps: 3.La salle, 4.In the end.", "Barack Obama (2009-2017) and Bush (2001-2009).",
                     "Built on 2023-04-20 here.", "x = 1234 5678", "A number like 1 234 567 people.",
                     "The phone was made in 1999-2004.", "Then call model.fit(X, y) and plt.show() to see it."):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text), [])

    def test_a_domain_in_code_is_found_in_strings_config_values_and_under_the_classic_suffixes(self):
        # GPT's review of a2419a6: skipping all code hid PERSONAL_SITE = "my-private-domain.com"
        for text in ('```python\nPERSONAL_SITE = "my-private-domain.com"\n```',
                     "```js\nfetch('janedoe.online/api')\n```",
                     '```yaml\nhost: my-private-domain.online\nport: 8080\n```',
                     "```ini\n[server]\nhost = mail.janedoe.me\n```",
                     "```nginx\nserver {\n    server_name janedoe.travel;\n}\n```",
                     'Set it with `SITE="janedoe.online"` first.', "Point it at `my-private-domain.com`.",
                     "```\ncurl janedoe.net/x\n```",
                     # GPT's review of 3cf52de: a trailing comment, several server names, a template literal
                     "```yaml\nhost: private.example.io # primary host\n```",
                     "```ini\nhost = private.example.io ; primary\n```",
                     "```nginx\nserver_name _ localhost second.example.io;\n```",
                     "```nginx\nserver_name localhost\n            third.example.io;\n```",
                     "```javascript\nconst domain = `private.example.io`;\n```",
                     "```javascript\nconst site = `${user}.private.example.io`;\n```"):
            with self.subTest(text=text):
                self.assertIn("url", b.private_data(text))
        for text in ("```python\nname = self.name\nplt.show()\nimage = Image.open(path)\n```",
                     "```js\nconst id = item.id;\nnode = node.next;\n```", "Call `app.run()` there.",
                     "```python\nimport torch.utils.data\nfrom kivy.app import App\n```",
                     '```csharp\nConsole.WriteLine($"Name: {myObject.Name}, City: {myObject.City}");\n```',
                     '```python\nprint(f"{self.name} at {user.city}")\n```',
                     "```javascript\nconst label = `${user.name} (${item.id})`;\n```",
                     "```yaml\nmodel: torch.nn # the module\n```",
                     # a fence's own backticks are not a template literal, with or without line breaks
                     "``` 0 3 * * * /path/to/script.sh ```", "```ruby rootProject.name = 'Parent' ```",
                     "```java for (Account record : Trigger.new) { } ```"):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text), [])

    def test_the_top_level_domains_are_the_icann_list_with_its_source_recorded(self):
        head = [l for l in b.TLD_FILE.read_text(encoding="utf-8").split("\n") if l.startswith("#")]
        self.assertTrue(any("publicsuffix.org" in l for l in head) and any("MPL" in l for l in head))
        self.assertTrue({"com", "me", "mil", "museum", "online", "technology", "travel", "eu", "uk"} <= b.TLD_SET)
        self.assertTrue({"\u0440\u0444", "\u4e2d\u56fd", "vermögensberater"} <= b.TLD_SET)  # IDN labels too (H4)
        self.assertGreater(len(b.TLD_SET), 1000)

    def test_a_pair_with_personal_data_in_the_prompt_or_the_reply_is_dropped_and_reported(self):
        rows = [message("p", None, "prompter", Q), message("a", "p", "assistant", A),
                message("p2", None, "prompter", "How do I reach jane@example.org about my bread order?"),
                message("a2", "p2", "assistant", A + " (2)"),
                message("p3", None, "prompter", Q + " Please answer."),
                message("a3", "p3", "assistant", A + " Ring 555-123-4567 or see https://bread.example.com.")]
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            kept = list(b.oasst2_pairs(oasst(Path(tmp) / "o.jsonl.gz", rows), dropped=dropped))
        self.assertEqual([k[0] for k in kept], ["a"])
        self.assertEqual(dropped, [("a2", ["email"]), ("a3", ["phone", "url"])])

    def test_a_taskmaster_dialogue_with_personal_data_in_any_turn_is_dropped_and_reported(self):
        # the owner's decision of 24 December 2026, after the Fable security review: Taskmaster-1 was approved with
        # no privacy filter, and the filter, run as a test, flagged 2,046 of its 13,170 records
        turn = lambda u, a: [{"speaker": "USER", "text": u}, {"speaker": "ASSISTANT", "text": a}]
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([
                {"conversation_id": "ok", "utterances": turn("A table for four, please.", "Booked for 7 pm.")},
                {"conversation_id": "tel", "utterances": turn("Sure, my number is 555-214-1364.", "Thanks.")},
                {"conversation_id": "mail", "utterances": turn("Hi.", "I'll send it to jane.doe@gmail.com.")},
                {"conversation_id": "ok", "utterances": turn("Two tickets, please.", "Done.")}]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual([k[0] for k in kept], ["ok#1", "ok#2"])
        self.assertEqual(dropped, [("tel", ["phone"]), ("mail", ["email"])])

    def test_a_taskmaster_dialogue_where_the_customer_gives_their_own_street_address_is_dropped(self):
        # GPT's review of b11aa03 (S1): the pattern scan found 111 kept dialogues with a customer's own street address,
        # which no rule dropped; a business's address (the theatre, the shop) stays
        turn = lambda u, a: [{"speaker": "USER", "text": u}, {"speaker": "ASSISTANT", "text": a}]
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([
                {"conversation_id": "ride", "utterances": turn("Please pick me up at 412 Oak Ridge Road.", "On the way.")},
                {"conversation_id": "home", "utterances": turn("Hi. Lunch for two. My address is 77 Birch Lane.", "Okay.")},
                {"conversation_id": "shop", "utterances": turn("Is that the store at 12 Main Street?", "Yes, open till 9.")},
                {"conversation_id": "agent", "utterances": turn("Where are you?", "I'm at 9 Elm Street, the garage.")},
                {"conversation_id": "late", "utterances": turn("The cinema at 3 Park Avenue, two tickets. "
                                                               "And deliver it to 8 Pine Court.", "Done.")}]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual([k[0] for k in kept], ["shop", "agent"])  # the agent's own place is the business's
        self.assertEqual(dropped, [("ride", ["address"]), ("home", ["address"]), ("late", ["address"])])
        self.assertFalse(b.customer_address("Is that the store at 12 Main Street?"))
        self.assertTrue(b.customer_address("We're at 1600 N Lake Shore Drive now."))

    def test_a_customer_address_on_a_numbered_street_is_found(self):
        # Codex's review of ff27851 (2): the street's name had to be a word, so 5th Avenue or 42nd Street was missed
        for text in ("My address is 123 5th Avenue.", "I live at 200 W 42nd Street.", "Deliver it to 12 1st Ave please.",
                     "I'm at 9 East 3rd St.", "Pick me up at 350 2nd Avenue.", "My address is 45 100 Street.",
                     # the same class nearby: names with an apostrophe or a hyphen, or after Saint shortened
                     "I live at 450 O'Farrell Street.", "I live at 450 O\u2019Farrell Street.",
                     "I live at 12 Wilkes-Barre Road.", "I live at 3 St. James Place."):
            with self.subTest(text=text):
                self.assertTrue(b.customer_address(text))
        for text in ("Is that the store at 12 5th Avenue?", "The theatre on 42nd Street, two tickets.",
                     "I live 3 blocks away."):
            with self.subTest(text=text):
                self.assertFalse(b.customer_address(text))

    def test_a_customer_address_on_a_walk_row_plaza_alley_park_or_point_or_of_four_words_is_found(self):
        # break test of 9c9c127, H10: these street types were not in STREET, and a name of four words (one of them
        # Jr.) did not fit its one to three
        for text in ("My address is 12 Zibber Walk.", "I live at 8 Zibber Row.", "I'm at 3 Zibber Plaza.",
                     "I live at 5 Zibber Alley.", "My address is 9 Zibber Park.", "I'm at 2 Zibber Point.",
                     "I live at 400 Zib Zab Zob Jr Blvd.", "I live at 400 Zib Zab Zob Jr. Blvd."):
            with self.subTest(text=text):
                self.assertTrue(b.customer_address(text))
        for text in ("Is that the blorvat shop at 12 Zibber Plaza?",  # a business: no cue
                     "I live a 10 minute walk from the blorvat park."):  # lower case: an everyday word, not a type
            with self.subTest(text=text):
                self.assertFalse(b.customer_address(text))

    def test_a_customer_address_after_a_ride_or_pickup_cue_or_with_the_cue_after_it_is_found(self):
        # break test of 9c9c127, H2: "a ride from", "picked up at", "my pickup location", "currently at", "located at",
        # "sent to" and "deliver the x to" were no cues, and a cue after the street ("... is my home") was never read
        for text in ("I need a ride from 412 Zibber Ridge Road to the blorvat.",
                     "I'd like to be picked up at 412 Zibber Ridge Road.", "Can I get picked up from 412 Zibber Ridge Road?",
                     "My pickup location is 412 Zibber Ridge Road.", "I'm currently at 412 Zibber Ridge Road.",
                     "I'm located at 412 Zibber Ridge Road.", "Please have the blorvat sent to 412 Zibber Ridge Road.",
                     "Please deliver the blorvat to 412 Zibber Ridge Road.", "412 Zibber Ridge Road is my home address, Zub.",
                     "412 Zibber Ridge Road, that's where I live."):
            with self.subTest(text=text):
                self.assertTrue(b.customer_address(text))
        for text in ("I need a ride from the blorvat shop to 12 Zibber Street.",  # a destination: often a business
                     "12 Zibber Street is my favourite blorvat shop.",  # no own-place words after it
                     "12 Zibber Street, the blorvat shop. Zub wants to know if it is near my house."):  # past 30 characters
            with self.subTest(text=text):
                self.assertFalse(b.customer_address(text))
        self.assertFalse(b.customer_address("12 Zibber Street is your home, Zub?", agent=True))  # the customer's cues only

    def test_the_build_lists_dropped_taskmaster_dialogues_by_id_and_category_only(self):
        t = BuildTests("test_the_corpus_has_only_the_pinned_sources_and_no_duplicates")
        t.setUp()
        self.addCleanup(remove_scratch, t.tmp)
        tm = t.raw / "taskmaster1/TM-1-2019/self-dialogs.json"
        rows = json.loads(tm.read_text(encoding="utf-8"))
        rows.append({"conversation_id": "dlg-tel", "utterances": [
            {"speaker": "USER", "text": "Book it under 555-143-2614."}, {"speaker": "ASSISTANT", "text": "Done."}]})
        tm.write_text(json.dumps(rows), encoding="utf-8")
        t.lock["datasets"]["taskmaster1-v9"]["files"]["TM-1-2019/self-dialogs.json"] = policy_gate.sha256_file(tm)
        t.lock_path.write_text(json.dumps(t.lock), encoding="utf-8")
        counts = t.build()
        self.assertIn({"id": "taskmaster1:self-dialogs:dlg-tel", "categories": ["phone"]}, counts["privacy_dropped"])
        self.assertNotIn("555-143-2614", json.dumps(counts))
        self.assertNotIn("555-143-2614", (t.tmp / "out/corpus.records.jsonl").read_text(encoding="utf-8"))

    def test_the_build_counts_the_dropped_records_by_id_and_category_only(self):
        t = BuildTests("test_the_corpus_has_only_the_pinned_sources_and_no_duplicates")
        t.setUp()
        self.addCleanup(remove_scratch, t.tmp)
        oasst(t.raw / b.OASST2_FILE, [message("p", None, "prompter", Q), message("a", "p", "assistant", A),
                                      message("p2", None, "prompter", "Is 10.0.0.1 my router's address?"),
                                      message("a2", "p2", "assistant", A + " (2)")])
        t.lock["datasets"]["oasst2-v9"]["files"][b.OASST2_FILE] = policy_gate.sha256_file(t.raw / b.OASST2_FILE)
        t.lock_path.write_text(json.dumps(t.lock), encoding="utf-8")
        counts = t.build()
        self.assertEqual(counts["privacy_dropped"], [{"id": "oasst2:a2", "categories": ["ip"]}])
        self.assertNotIn("10.0.0.1", json.dumps(counts))
        self.assertNotIn("10.0.0.1", (t.tmp / "out/corpus.records.jsonl").read_text(encoding="utf-8"))

    def test_a_turn_is_filtered_as_it_trains_with_each_run_of_blanks_in_a_line_as_one_space(self):
        # break test of 4fe9b44, H4: the filter read each turn as written, but the record trains on clean()ed text,
        # where a no-break space or a double space is one space: "555 123 4567" and "I'm at" were missed
        turn = lambda u, a: [{"speaker": "USER", "text": u}, {"speaker": "ASSISTANT", "text": a}]
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([
                {"conversation_id": "nbsp", "utterances": turn("Call me on 555\u00a0123\u00a04567 please.", "Done.")},
                {"conversation_id": "double", "utterances": turn("Hi, I'm  at 412 Oak Ridge Road.", "Okay.")},
                {"conversation_id": "ok", "utterances": turn("A table\u00a0for  four, please.", "Booked for 7 pm.")}]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual([k[0] for k in kept], ["ok"])
        self.assertEqual(dropped, [("nbsp", ["phone"]), ("double", ["address"])])
        self.assertEqual(b._line_view("a\u00a0 b\t\tc\nd  e"), "a b c\nd e")  # its line breaks kept (d7ba0a9)

    def test_a_turn_is_filtered_with_its_line_breaks_joined_as_it_trains(self):
        # break test of 9c9c127, H15: the filter kept a turn's line breaks, but the record trains with them joined by
        # a space, so "555\n0142" was two short runs to the filter and "555 0142" in training; a phone word on the
        # line before the number is now read too
        turn = lambda u: [{"speaker": "USER", "text": u}, {"speaker": "ASSISTANT", "text": "Blorvat noted."}]
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([
                {"conversation_id": "split", "utterances": turn("My number is 555\n0142 if needed, Zub.")},
                {"conversation_id": "label", "utterances": turn("Zub here. Phone:\nit is 555-0142")},
                {"conversation_id": "ok", "utterances": turn("Two blorvats,\nplease.")}]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual(kept, [("ok", "Customer: Two blorvats, please.\nAgent: Blorvat noted.")])
        self.assertEqual(dropped, [("split", ["phone"]), ("label", ["phone"])])

    def test_a_short_number_in_reply_to_a_turn_asking_for_a_phone_is_a_phone(self):
        # break test of 4fe9b44, H3: a 7- or 8-digit number needed its cue in its own turn, so the answer to
        # "What phone number should I put it under?" was kept; an order number or a date in reply stays
        turn = lambda a, u: [{"speaker": "ASSISTANT", "text": a}, {"speaker": "USER", "text": u},
                             {"speaker": "ASSISTANT", "text": "Done."}]
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([
                {"conversation_id": "asked", "utterances": turn("What phone number should I put the booking under?",
                                                                "It's 555-1234.")},
                {"conversation_id": "bare", "utterances": turn("What's the best number to reach you?", "5551234")},
                {"conversation_id": "count", "utterances": turn("How many people?", "It's 555-1234.")},
                {"conversation_id": "order", "utterances": turn("What's your order number?", "It's 7741234.")},
                {"conversation_id": "date", "utterances": turn("And your phone number?", "Oh, on 2023-11-05.")}]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual([k[0] for k in kept], ["count", "order", "date"])
        self.assertEqual(dropped, [("asked", ["phone"]), ("bare", ["phone"])])
        self.assertEqual(b.private_data("It's 555-1234."), [])
        self.assertEqual(b.private_data("It's 555-1234.", phone_asked=True), ["phone"])

    def test_an_answer_after_a_blank_turn_or_a_second_turn_of_either_side_is_read_with_the_ask(self):
        # break test of 9c9c127, H5: the ask was read from the one turn before, whoever spoke it, blank or not, so an
        # answer after "Sure.", an empty turn or the agent's "No rush." was read with no ask
        phone, place = "What phone number should I put the blorvat under?", "Where should the driver pick you up, Zub?"
        cases = {}
        for kind, ask, answer in (("phone", phone, "Zub, 555-0142."), ("address", place, "77 Zibber Lane, please.")):
            for between, who in (("sure", "USER"), ("empty", "USER"), ("blank", "USER"), ("norush", "ASSISTANT")):
                text = {"sure": "Sure, Zub.", "empty": "", "blank": "  ", "norush": "No rush, Zub."}[between]
                cases[f"{kind}-{between}"] = [("ASSISTANT", ask), (who, text), ("USER", answer)]
        cases["phone-again"] = [("USER", "Hi, Zub."), ("ASSISTANT", phone), ("ASSISTANT", "Zub, 555-0142.")]  # as before
        cases["moved-on"] = [("ASSISTANT", phone), ("USER", "No, Zub."), ("ASSISTANT", "Anything else for the blorvat?"),
                             ("USER", "Zub, 555-0142.")]  # the agent's last turn asks nothing
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([{"conversation_id": k, "utterances": [{"speaker": s, "text": t} for s, t in v]}
                                        for k, v in cases.items()]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual([k[0] for k in kept], ["moved-on"])
        self.assertEqual(dropped, [(k, [k.split("-")[0]]) for k in cases if k != "moved-on"])

    def test_a_copy_of_a_dialogue_dropped_for_personal_data_is_dropped_with_it(self):
        # break test of 9c9c127, H6: each record was judged alone, so a numbered copy or a near-copy of a dropped
        # dialogue was kept with the same number in a form no rule reads (spelled out), though the holdout's unit rule
        # (_holdout_units) makes them one conversation
        story = lambda w: (f"I would like two {w}s with extra zib and a side of zab for the long ride home tonight, and "
                           f"the {w}s should be warm when they get to the zibber depot")  # noqa: E731
        agent = lambda w: f"Will do, the {w}s are ready at four and the driver knows the way to the depot."  # noqa: E731
        spelled = "five five five, oh one four two"
        rows = [("dlg-x", "blorvat", "Call me at 555-0142."), ("dlg-x", "blorvat", f"Ring {spelled}."),
                ("dlg-y", "frindle", "My cell is 555-0142."), ("dlg-z", "frindle", f"Ring {spelled}, Zub."),
                ("dlg-v1", "quopple", "Thanks."), ("dlg-v2", "quopple", "Thanks, Zub."),  # near-copies, nothing to drop
                ("dlg-w", "snarf", "Thanks.")]
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([{"conversation_id": cid, "utterances": [
                {"speaker": "USER", "text": f"{story(w)}. {tail}"}, {"speaker": "ASSISTANT", "text": agent(w)}]}
                for cid, w, tail in rows]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual([k[0] for k in kept], ["dlg-v1", "dlg-v2", "dlg-w"])
        self.assertEqual(dropped, [("dlg-x#1", ["phone"]), ("dlg-x#2", ["copy"]), ("dlg-y", ["phone"]), ("dlg-z", ["copy"])])
        units = b._holdout_units([dict(id=i, group=i, text=t) for i, t in kept])  # the near-copies kept are one unit
        self.assertEqual(sorted(len(u) for u in units), [1, 2])

    def test_a_number_asked_for_without_a_phone_word_or_named_after_it_is_a_phone(self):
        # break test of 9c9c127, H3: PHONE_ASKED needed a phone word, so "What name and number ...?" left the answer
        # kept, and a cue after the number in its own turn ("... is my cell") was never read
        asks = ["What name and number should I put the blorvat under?", "What number should I use for the blorvat?",
                "Can I get a number for the blorvat booking?", "Is there a number we can text you at, Zub?"]
        others = {"order": "What's your blorvat order number?", "count": "A number of blorvats are left, Zub."}
        turn = lambda a: [{"speaker": "ASSISTANT", "text": a}, {"speaker": "USER", "text": "Zub, 555-0142."},
                          {"speaker": "ASSISTANT", "text": "Blorvat booked."}]
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([{"conversation_id": f"ask{i}", "utterances": turn(a)} for i, a in enumerate(asks)]
                                       + [{"conversation_id": k, "utterances": turn(a)} for k, a in others.items()]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual([k[0] for k in kept], list(others))
        self.assertEqual(dropped, [(f"ask{i}", ["phone"]) for i in range(len(asks))])
        for text in ("555-0142 is my cell, Zub.", "Zub at 555-0142, ring me then.", "(555) 0142 for the blorvat"):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text), ["phone"])
        for text in ("Zub, 555-0142 blorvats please.", "Zub, 555-0142.\nMy cell is off."):  # no cue; a cue a line on
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text), [])

    def test_a_seven_digit_phone_written_with_one_dot_after_a_cue_or_an_ask_is_a_phone(self):
        # break test of 9c9c127, H9: 555.1234 was skipped as a decimal before any cue was read
        for text, asked in (("Call me at 555.0142, Zub.", False), ("My cell is 555.0142.", False),
                            ("555.0142 is my cell, Zub.", False), ("Zub, 555.0142.", True)):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text, phone_asked=asked), ["phone"])
        for text in ("The blorvat weighs 555.0142 zibs.", "Zub, pi is 3.1415926 or so.", "Call me at 55.50142, Zub."):
            with self.subTest(text=text):  # a decimal with no cue; 8 digits; not the 3.4 form
                self.assertEqual(b.private_data(text), [])

    def test_an_unseparated_seven_or_eight_digit_number_named_a_phone_after_it_is_a_phone(self):
        # Codex's review of 4c24dda (5079939889): an unseparated number was read for a cue before it only, so
        # "5550142 is my phone number." was kept; the same words after it, as for a separated number (H3)
        for text in ("5550142 is my phone number.", "5550142 is my cell, Zub.", "55501423 is my landline.",
                     "5550142 is my number.", "5550142's my mobile.", "5550142\u2019s my mobile.",
                     "5550142, that's my cell.", "5550142, that is my cell.", "Zub, 5550142 is our home phone.",
                     "5550142 (my cell) for the blorvat.", "5550142, call me after six.",
                     "5550142 is the best number to reach me."):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text), ["phone"])
        # a phone word right after the number names what it counts; "my order number" is no phone; a date stays a
        # date; a cue a line on is not read
        for text in ("We handled 2500000 phone calls last year.", "It sends 1500000 text messages a day.",
                     "The blorvat sold 5551234 copies, mostly by phone.", "We have 1500000 users on our mobile app.",
                     "5551234 is my order number.", "5551234 is my confirmation number, Zub.",
                     "20231105 is my phone's purchase date.", "Zub, 5551234\nis my cell."):
            with self.subTest(text=text):
                self.assertEqual(b.private_data(text), [])
        turn = lambda u: [{"speaker": "USER", "text": u}, {"speaker": "ASSISTANT", "text": "Thanks, Zub."}]
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([{"conversation_id": "tel", "utterances": turn("5550142 is my phone number.")},
                                        {"conversation_id": "calls", "utterances": turn("We get 2500000 phone calls.")}]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual(([k[0] for k in kept], dropped), (["calls"], [("tel", ["phone"])]))

    def test_a_customer_address_given_in_other_common_ways_is_found(self):
        # break test of 4fe9b44, H1: the curly apostrophe, "we live", "staying at", a Circle or a Terrace, a house
        # number with a letter, the agent giving the address back, and a bare address in answer to "where are you?"
        for text in ("I\u2019m at 412 Oak Ridge Road.", "We live at 412 Oak Ridge Road, so start there.",
                     "I'm staying at 412 Oak Ridge Road.", "I live at 23 Maple Circle.", "Deliver to 12B Oak Road.",
                     "Our home is 5 Elm Terrace.", "Please ship it to 40 Cedar Trail."):
            with self.subTest(text=text):
                self.assertTrue(b.customer_address(text))
        self.assertTrue(b.customer_address("I'll have the car pick you up at 412 Oak Ridge Road.", agent=True))
        self.assertTrue(b.customer_address("We'll deliver it to your home at 77 Birch Lane.", agent=True))
        for text in ("Yes, it is at 412 Oak Ridge Road.", "I'm at 9 Elm Street, the garage."):  # the business's own
            with self.subTest(text=text):
                self.assertFalse(b.customer_address(text, agent=True))
        turn = lambda a, u: [{"speaker": "ASSISTANT", "text": a}, {"speaker": "USER", "text": u},
                             {"speaker": "ASSISTANT", "text": "Booked."}]
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([
                {"conversation_id": "pickup", "utterances": turn("Where should the driver pick you up?",
                                                                 "412 Oak Ridge Road, please.")},
                {"conversation_id": "where", "utterances": turn("Where are you now?", "Outside 9 Elm Street.")},
                {"conversation_id": "echo", "utterances": [
                    {"speaker": "USER", "text": "Book me a ride."},
                    {"speaker": "ASSISTANT", "text": "The car will pick you up at 412 Oak Ridge Road."}]},
                {"conversation_id": "headed", "utterances": turn("Where are you headed?", "To 412 Oak Ridge Road.")},
                {"conversation_id": "theatre", "utterances": turn("Which theatre?", "The one at 12 Main Street.")}]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual([k[0] for k in kept], ["headed", "theatre"])  # a destination, a business
        self.assertEqual(dropped, [("pickup", ["address"]), ("where", ["address"]), ("echo", ["address"])])

    def test_a_bare_address_answering_where_something_is_to_be_delivered_is_found(self):
        # break test of 9c9c127, H1: the delivery ask needed "deliver" to end the word and "your" before "address",
        # so "Where would you like it delivered?" or "What's the delivery address?" was not read as an ask
        asks = ["Where would you like the blorvat delivered?", "Blorvat, what's the delivery address?",
                "What address should we send the blorvat to?", "Where do you want the blorvat delivered?",
                "Where should the blorvat be delivered?", "And the home address for the blorvat?",
                "Where are we shipping the blorvat?"]
        others = {"shop": "Where's the blorvat shop that delivers?",  # a business that delivers, not where to
                  "store": "Which blorvat store is the pickup location?",  # a pickup order: the shop's place
                  "of": "What's the address of the blorvat theatre?"}
        turn = lambda a: [{"speaker": "ASSISTANT", "text": a}, {"speaker": "USER", "text": "77 Zibber Lane, please."},
                          {"speaker": "ASSISTANT", "text": "Grand, the blorvat is on its way."}]
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([{"conversation_id": f"ask{i}", "utterances": turn(a)} for i, a in enumerate(asks)]
                                       + [{"conversation_id": k, "utterances": turn(a)} for k, a in others.items()]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual([k[0] for k in kept], list(others))
        self.assertEqual(dropped, [(f"ask{i}", ["address"]) for i in range(len(asks))])

    def test_the_agent_giving_back_a_delivery_or_pickup_address_is_found(self):
        # break test of 9c9c127, H4: YOUR_PLACE needed the noun right after "your", and "to you/your" after deliver,
        # so "your delivery address is ..." or "We'll deliver it to <street>" in the agent's turn was missed
        for text in ("Grand, your delivery address is 77 Zibber Lane.", "Your pickup address is 77 Zibber Lane.",
                     "Your pickup location is 77 Zibber Lane.", "We'll deliver the blorvat to 77 Zibber Lane.",
                     "Delivering to 77 Zibber Lane now, Zub.", "I'm sending the driver to 77 Zibber Lane.",
                     "Your driver will meet you at 77 Zibber Lane."):
            with self.subTest(text=text):
                self.assertTrue(b.customer_address(text, agent=True))
        for text in ("You can ship the blorvat to our depot at 12 Main Street.",  # the business's own place
                     "Please send the blorvat to 12 Main Street, our depot."):
            with self.subTest(text=text):
                self.assertFalse(b.customer_address(text, agent=True))
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([{"conversation_id": "echo", "utterances": [
                {"speaker": "USER", "text": "Send the blorvat home, Zub."},
                {"speaker": "ASSISTANT", "text": "Grand, your delivery address is 77 Zibber Lane."}]}]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual((kept, dropped), ([], [("echo", ["address"])]))

    def test_a_customer_asking_to_deliver_my_or_our_thing_to_a_street_gives_their_address(self):
        # Codex's review of 4c24dda (5079939900): the customer's delivery cue took "it", "them" and "the <word>" as
        # its object, not "my <word>" or "our <word>"
        for text in ("Please deliver my order to 77 Zibber Lane.", "Please send my blorvat to 77 Zibber Lane.",
                     "Ship our blorvats to 77 Zibber Lane, Zub.", "Can you deliver our order to 77 Zibber Lane?"):
            with self.subTest(text=text):
                self.assertTrue(b.customer_address(text))
        for text in ("Can I pick up my order at 12 Zibber Street?",  # a pickup at the business
                     "Is my blorvat still at the shop at 12 Zibber Street?"):
            with self.subTest(text=text):
                self.assertFalse(b.customer_address(text))
        # in the agent's turn "our" is the business's: its own place stays
        self.assertFalse(b.customer_address("We deliver our blorvats to 12 Zibber Street, our depot.", agent=True))
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([{"conversation_id": "mine", "utterances": [
                {"speaker": "USER", "text": "Please deliver my order to 77 Zibber Lane."},
                {"speaker": "ASSISTANT", "text": "Okay, Zub."}]}]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual((kept, dropped), ([], [("mine", ["address"])]))

    def test_a_bare_address_answering_a_request_for_your_street_or_full_address_is_found(self):
        # Codex's review of 4c24dda (5079939922): PLACE_ASKED's modifiers between "your" and "address" left out
        # "street", so the answer to "What is your street address?" was kept, and so with "full"
        asks = ["What is your street address?", "Zub, what's your street address for the blorvat?",
                "Can I get your full street address?", "And your full address, Zub?"]
        others = {"theatre": "What's the street address of the blorvat theatre?"}  # the business's, as "the address"
        turn = lambda a: [{"speaker": "ASSISTANT", "text": a}, {"speaker": "USER", "text": "77 Zibber Lane."},
                          {"speaker": "ASSISTANT", "text": "Thanks, Zub."}]
        rows = [{"conversation_id": f"ask{i}", "utterances": turn(a)} for i, a in enumerate(asks)]
        rows += [{"conversation_id": k, "utterances": turn(a)} for k, a in others.items()]
        rows.append({"conversation_id": "agent", "utterances": [  # the customer asks for the business's address
            {"speaker": "USER", "text": "What is your street address?"},
            {"speaker": "ASSISTANT", "text": "We're at 12 Zibber Street."}, {"speaker": "USER", "text": "Thanks, Zub."}]})
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps(rows))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual([k[0] for k in kept], [*others, "agent"])
        self.assertEqual(dropped, [(f"ask{i}", ["address"]) for i in range(len(asks))])

    def test_a_system_turn_giving_the_customer_s_address_back_is_read_as_the_agent_s(self):
        # break test of 4a22ae3, H7: a SYSTEM turn trains as "Agent:", but the address rule read USER and ASSISTANT
        # turns only, so "The car will pick you up at <street>" in a SYSTEM turn was kept
        cases = {"echo": [("USER", "Book the blorvat car, Zub."),
                          ("SYSTEM", "The car will pick you up at 77 Zibber Lane.")],
                 "shop": [("USER", "Where is the frindle shop?"),
                          ("SYSTEM", "The frindle shop is at 12 Zibber Street.")]}  # the business's own place
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([{"conversation_id": k, "utterances": [{"speaker": s, "text": t} for s, t in v]}
                                        for k, v in cases.items()]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual([k[0] for k in kept], ["shop"])
        self.assertEqual(dropped, [("echo", ["address"])])
        self.assertTrue(kept[0][1].split("\n")[1].startswith("Agent: "))  # a SYSTEM turn trains as the agent's

    def test_a_copy_in_the_other_taskmaster_file_of_a_dropped_dialogue_is_dropped_with_it(self):
        # break test of 4a22ae3, H5: the copy rule joined dialogues within one file only, though the holdout's units
        # join both files, so a near-copy in woz-dialogs.json of a dialogue dropped in self-dialogs.json was kept
        t = BuildTests("test_the_corpus_has_only_the_pinned_sources_and_no_duplicates")
        t.setUp()
        self.addCleanup(remove_scratch, t.tmp)
        story = ("I would like two frindles with extra zib and a side of zab for the long ride home tonight, and the "
                 "frindles should be warm when they get to the zibber depot.")
        agent = "Will do, the frindles are ready at four and the driver knows the way to the depot."

        def dialogue(cid, tail):
            return {"conversation_id": cid, "utterances": [{"speaker": "USER", "text": f"{story} {tail}"},
                                                           {"speaker": "ASSISTANT", "text": agent}]}

        other = {"conversation_id": "dlg-w", "utterances": [
            {"speaker": "USER", "text": "Two large pizzas for pickup, please."},
            {"speaker": "ASSISTANT", "text": "Sure, what toppings would you like?"}]}
        files = {"self-dialogs.json": [dialogue("dlg-y", "Book it under 555-143-2614."), other],
                 "woz-dialogs.json": [dialogue("dlg-z", "Book it under five five five, one four three, two six one "
                                                        "four.")]}  # a form no rule reads
        for name, rows in files.items():
            tm = t.raw / "taskmaster1/TM-1-2019" / name
            tm.write_text(json.dumps(rows), encoding="utf-8")
            t.lock["datasets"]["taskmaster1-v9"]["files"][f"TM-1-2019/{name}"] = policy_gate.sha256_file(tm)
        t.lock_path.write_text(json.dumps(t.lock), encoding="utf-8")
        counts = t.build()
        self.assertEqual([d for d in counts["privacy_dropped"] if d["id"].startswith("taskmaster1:")],
                         [{"id": "taskmaster1:self-dialogs:dlg-y", "categories": ["phone"]},
                          {"id": "taskmaster1:woz-dialogs:dlg-z", "categories": ["copy"]}])
        rows = [json.loads(l) for l in (t.tmp / "out/corpus.records.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(r["id"], r["source_refs"][0].rsplit("/", 1)[1]) for r in rows if r["source"] == "taskmaster1-v9"],
                         [("taskmaster1:self-dialogs:dlg-w", "self-dialogs.json")])

    def test_the_pickup_and_delivery_forms_the_break_test_of_4a22ae3_found_are_read(self):
        # break test of 4a22ae3, H1: the address rule is a list of phrases, and common ways of giving a pickup point
        # or delivery address (a vehicle "from" it, "a pickup at", "I'll be waiting at", "picking you up at", "your
        # driver will arrive at") or of asking for one ("Where would you like to be picked up?", "your current
        # location") were on no list, so the dialogue was kept
        for text in ("Can I get an Uber from 77 Zibber Lane to the blorvat dome?", "A cab from 77 Zibber Lane, Zub.",
                     "Please send a car to 77 Zibber Lane.", "I need a pickup at 77 Zibber Lane.",
                     "Pick up from 77 Zibber Lane, please.", "Could you be picking me up at 77 Zibber Lane?",
                     "We will be at 77 Zibber Lane.", "I\u2019ll be waiting at 77 Zibber Lane.",
                     "Deliver our two blorvats to 77 Zibber Lane.", "Ship two blorvats to 77 Zibber Lane."):
            with self.subTest(text=text):
                self.assertTrue(b.customer_address(text))
        for text in ("Okay Zub, picking you up at 77 Zibber Lane.", "Your car will arrive at 77 Zibber Lane.",
                     "I have your pick-up at 77 Zibber Lane."):
            with self.subTest(text=text):
                self.assertTrue(b.customer_address(text, agent=True))
        for ask in ("Where would you like to be picked up, Zub?", "What is your current location?",
                    "And your shipping address?", "What's your mailing address for the blorvat?",
                    "What is your pick up location?", "What address are you at?", "Where will you be?"):
            with self.subTest(ask=ask):
                self.assertTrue(b.PLACE_ASKED.search(ask))
        for ask in ("What address are you going to?", "Where will you be going?", "What's your destination address?"):
            with self.subTest(ask=ask):  # a destination, often a business
                self.assertFalse(b.PLACE_ASKED.search(ask))
        self.assertFalse(b.customer_address("The blorvat show will be at 12 Zibber Street."))  # a business's place
        self.assertFalse(b.customer_address("The driver will arrive at the blorvat dome, 12 Zibber Street.", agent=True))
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([{"conversation_id": "picked", "utterances": [
                {"speaker": "ASSISTANT", "text": "Where do you want to be picked up?"},
                {"speaker": "USER", "text": "77 Zibber Lane."}, {"speaker": "ASSISTANT", "text": "Booked, Zub."}]}]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual((kept, dropped), ([], [("picked", ["address"])]))

    def test_a_cue_and_its_value_in_two_turns_of_one_side_are_read_together(self):
        # break test of 4a22ae3, H2: each turn was read alone, so a cue in one turn and its value in the next turn of
        # the same side, which the record trains on adjacent lines, were read by no rule
        cases = {"home": ([("USER", "We live at"), ("USER", "77 Zibber Lane, Zub."), ("ASSISTANT", "Noted.")], ["address"]),
                 "reach": ([("USER", "You can reach me at"), ("USER", "555-0142 for the blorvat."),
                            ("ASSISTANT", "Got it.")], ["phone"]),
                 "halves": ([("USER", "Zub here, my number is 555"), ("USER", "0142"), ("ASSISTANT", "Thank you.")],
                            ["phone"]),
                 "agent": ([("USER", "Book the frindle cab."), ("ASSISTANT", "The cab will pick you up at"),
                            ("ASSISTANT", "77 Zibber Lane.")], ["address"])}
        others = {"table": [("USER", "A table for two at 7, Zub."), ("USER", "And 12 blorvats."),
                            ("ASSISTANT", "Booked.")]}  # nothing to join into personal data
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([{"conversation_id": k, "utterances": [{"speaker": s, "text": t} for s, t in v]}
                                        for k, v in [*((k, v) for k, (v, _) in cases.items()), *others.items()]]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual([k[0] for k in kept], ["table"])
        self.assertEqual(dropped, [(k, kinds) for k, (_, kinds) in cases.items()])

    def test_an_ask_is_carried_across_the_asker_s_runs_that_ask_nothing(self):
        # break test of 4a22ae3, H3: the ask was read from the other side's last run only, so an answer after a filler
        # pair ("Hold on." / "Sure, take your time.") was read with no ask
        cases = {"address": [("ASSISTANT", "Where should the frindle van pick you up?"), ("USER", "Hold on, Zub."),
                             ("ASSISTANT", "Sure, take your time."), ("USER", "77 Zibber Lane.")],
                 "phone": [("ASSISTANT", "What phone number should the blorvat go under?"), ("USER", "One moment."),
                           ("ASSISTANT", "No problem."), ("USER", "555-0142.")],
                 "phone-twice": [("ASSISTANT", "What number can we reach you at, Zub?"), ("USER", "Wait."),
                                 ("ASSISTANT", "Okay."), ("USER", "Still looking for it."), ("ASSISTANT", "Fine."),
                                 ("USER", "555-0177.")]}
        others = {"moved-on": [("ASSISTANT", "What's the best number for the frindle order?"), ("USER", "Later."),
                               ("ASSISTANT", "Anything else for the frindle?"), ("USER", "555-0199.")]}
        dropped = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self-dialogs.json"
            path.write_text(json.dumps([{"conversation_id": k, "utterances": [{"speaker": s, "text": t} for s, t in v]}
                                        for k, v in {**cases, **others}.items()]))
            kept = list(b.taskmaster_dialogues(path, dropped=dropped))
        self.assertEqual([k[0] for k in kept], ["moved-on"])  # the agent's last run asks something else
        self.assertEqual(dropped, [(k, [k.split("-")[0]]) for k in cases])


class SourceSelectionTests(unittest.TestCase):
    def setUp(self):
        self.t = BuildTests("test_the_corpus_has_only_the_pinned_sources_and_no_duplicates")
        self.t.setUp()
        self.addCleanup(remove_scratch, self.t.tmp)

    def build(self, sources):
        with patch.object(policy_gate, "LOCK_PATH", self.t.lock_path):
            return b.build(self.t.raw, self.t.tmp / "out", sources=sources)

    def test_only_the_chosen_sources_are_built_and_the_others_need_no_files(self):
        (self.t.raw / "abcd_v1.1.json.gz").unlink()  # not chosen, so not read or checked
        counts = self.build(["gutenberg-v9", "taskmaster1-v9"])
        rows = [json.loads(l) for l in (self.t.tmp / "out/corpus.records.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual({r["source"] for r in rows}, {"gutenberg-v9", "taskmaster1-v9"})
        self.assertEqual(counts["sources"], ["gutenberg-v9", "taskmaster1-v9"])
        self.assertEqual(set(counts["records"]), {"gutenberg-v9", "taskmaster1-v9"})

    def test_a_chosen_source_is_still_checked_against_the_lock(self):
        (self.t.raw / "abcd_v1.1.json.gz").write_bytes(b"changed")
        with self.assertRaises(SystemExit) as e:
            self.build(["abcd-v9"])
        self.assertIn("abcd-v9", str(e.exception))

    def test_an_unknown_or_repeated_or_empty_choice_is_refused(self):
        for sources in (["fineweb-edu"], ["gutenberg-v9", "gutenberg-v9"], []):
            with self.subTest(sources=sources), self.assertRaises(SystemExit):
                self.build(sources)

    def test_the_default_is_every_source(self):
        self.assertEqual(self.build(None)["sources"], list(b.SOURCES))

    def test_the_option_reads_a_comma_separated_list(self):
        self.assertEqual(b.parse_sources("oasst2-v9, gutenberg-v9"), ["oasst2-v9", "gutenberg-v9"])


def dialogue(source, i, words):
    rid = f"{source}:{i}"
    return dict(id=rid, source=source, group=rid, repeat=1, source_refs=["x"],
                text=" ".join(f"{source}{i}w{j}" for j in range(words)))  # no two dialogues alike


def book(n, k, words):
    return dict(id=f"gutenberg:{n}:{k}", source="gutenberg-v9", group=f"gutenberg:{n}", repeat=1,
                source_refs=[f"Project Gutenberg ebook {n}"], text=" ".join(["prose"] * words))


def words(r):
    return len(r["text"].split())


class SamplerTests(unittest.TestCase):
    """The v9-C first experiment (decision 6, 24 December 2026): 20% of each dialogue source held out by group
    and shared by every arm, then each arm sampled to one token budget, 0.8 x dialogue / 0.4, at 80/20 and
    60/40 books/dialogue."""

    def setUp(self):
        self.records = ([dialogue("oasst2-v9", i, 10) for i in range(100)]
                        + [dialogue("taskmaster1-v9", i, 20) for i in range(50)]
                        + [book(n, k, 50) for n in range(20) for k in range(40)])

    def sample(self, **kw):
        return b.sample_arms(self.records, words, **kw)

    def test_a_fifth_of_each_dialogue_source_is_held_out_by_group_and_no_book(self):
        got = self.sample()
        held = got["holdout"]
        for source, per, total in (("oasst2-v9", 10, 1000), ("taskmaster1-v9", 20, 1000)):
            tokens = sum(words(r) for r in held if r["source"] == source)
            self.assertGreaterEqual(tokens, 0.2 * total, source)
            self.assertLess(tokens, 0.2 * total + per, source)
        self.assertFalse([r for r in held if r["source"] == "gutenberg-v9"])
        held_groups = {r["group"] for r in held}
        for arm in got["arms"].values():
            self.assertFalse(held_groups & {r["group"] for r in arm}, "a held-out group in an arm")

    def test_a_holdout_far_over_its_fraction_stops_instead_of_being_reported_as_a_fifth(self):
        # Fable's correctness review of 1678f36 (3): one large unit (or a tiny source) held out 33% to 84% of a
        # source while the report said 0.2; fixture dialogues of one size hid it
        big = [dict(dialogue("oasst2-v9", 0, 10), group="g", id=f"oasst2-v9:big{i}") for i in range(80)]
        rest = [dialogue("oasst2-v9", i, 10) for i in range(1, 21)]
        records = big + rest + [dialogue("taskmaster1-v9", i, 20) for i in range(50)] + [
            book(n, k, 50) for n in range(20) for k in range(40)]
        stops = 0
        for seed in range(10):
            try:
                got = b.sample_arms(records, words, seed=seed)
            except SystemExit as e:
                self.assertIn("holdout", str(e))
                stops += 1
                continue
            held = sum(words(r) for r in got["holdout"] if r["source"] == "oasst2-v9")
            self.assertLessEqual(held / sum(words(r) for r in records if r["source"] == "oasst2-v9"), 0.2 + b.HOLDOUT_SLACK)
        self.assertGreater(stops, 0)  # the seeds that put the big unit first
        tiny = [dialogue("oasst2-v9", i, 10) for i in range(3)] + self.records[100:]
        with self.assertRaises(SystemExit) as e:
            b.sample_arms(tiny, words)
        self.assertIn("holdout", str(e.exception))

    def test_near_copies_in_two_dialogue_sources_are_held_out_together(self):
        # GPT's review of 7de46fe (S1): units were made per source, so a Taskmaster dialogue could be held out while
        # its near-copy in ABCD trained
        copies = [dict(dialogue("abcd-v9", 1000 + i, 10), text=self.records[i]["text"]) for i in range(100)]
        records = self.records + copies
        for seed in range(5):
            got = b.sample_arms(records, words, seed=seed)
            held = {r["text"] for r in got["holdout"]}
            for name, arm in got["arms"].items():
                self.assertFalse(held & {r["text"] for r in arm}, f"seed {seed}: a held-out text in {name}")

    def test_each_source_gets_its_holdout_when_its_units_are_shared_with_an_earlier_source(self):
        # Codex's review of ff27851 (4): a unit spanning two sources was drawn by the first only, so z-v9, whose every
        # dialogue is a copy of an a-v9 one, held out 0 of its 10 at seed 4 and nothing said so
        a = [dialogue("a-v9", i, 10) for i in range(100)]
        z = [dict(dialogue("z-v9", i, 10), text=a[i]["text"]) for i in range(10)]
        records = a + z + [book(n, k, 50) for n in range(20) for k in range(40)]
        got = b.sample_arms(records, words, seed=4)
        held = got["holdout"]
        self.assertGreaterEqual(sum(r["source"] == "z-v9" for r in held), 2)  # 20% of z-v9's 10
        for seed in range(10):
            try:
                got = b.sample_arms(records, words, seed=seed)
            except SystemExit as e:
                self.assertIn("holdout", str(e))  # over a fraction: the stop of Fable's review of 1678f36
                continue
            for source, total in (("a-v9", 1000), ("z-v9", 100)):
                n = sum(words(r) for r in got["holdout"] if r["source"] == source)
                self.assertGreaterEqual(n, 0.2 * total, f"seed {seed}: {source}")
                self.assertEqual(got["report"]["holdout"]["tokens"][source], n)
            self.assertEqual(got["report"]["holdout"]["units"], len({r["text"] for r in got["holdout"]}))

    def test_nothing_left_to_sample_stops_with_a_message_not_a_traceback(self):
        # the same review: a holdout of 0.999, a one-unit source or zero token counts divided by zero
        one = [dict(dialogue("oasst2-v9", i, 10), group="one") for i in range(5)] + self.records[100:]
        for name, call in (("0.999", lambda: b.sample_arms(self.records, words, holdout=0.999)),
                           ("one unit", lambda: b.sample_arms(one, words)),
                           ("zero tokens", lambda: b.sample_arms(self.records, lambda r: 0))):
            with self.subTest(name), self.assertRaises(SystemExit):
                call()

    def test_every_arm_gets_the_same_budget_at_its_mix(self):
        got = self.sample()
        budget = 0.8 * 2000 / 0.4
        self.assertEqual(got["report"]["budget_tokens"], round(budget))
        for name, share in (("80-20", 0.2), ("60-40", 0.4)):
            arm = got["arms"][name]
            total = sum(words(r) for r in arm)
            dia = sum(words(r) for r in arm if r["source"] != "gutenberg-v9")
            self.assertGreaterEqual(total, budget, name)
            self.assertLessEqual(total, budget + 2 * 50, name)  # at most one record over, per side
            self.assertAlmostEqual(dia / budget, share, delta=0.02, msg=name)
            self.assertEqual(got["report"]["arms"][name]["tokens"]["total"], total)
        # the 60/40 arm takes every dialogue the holdout leaves
        trainable = {r["id"] for r in self.records if r["source"] != "gutenberg-v9"} - {r["id"] for r in got["holdout"]}
        self.assertEqual({r["id"] for r in got["arms"]["60-40"] if r["source"] != "gutenberg-v9"}, trainable)

    def test_the_report_gives_each_arm_s_overshoot_of_the_budget_and_the_spread_between_arms(self):
        # GPT's review of a2419a6: the budget is a target; whole records overshoot it a little, unequally
        got = self.sample()["report"]
        totals = {name: arm["tokens"]["total"] for name, arm in got["arms"].items()}
        for name, total in totals.items():
            self.assertEqual(got["arms"][name]["over_budget"], total - got["budget_tokens"])
            self.assertGreaterEqual(got["arms"][name]["over_budget"], 0)
        self.assertEqual(got["arm_total_spread"], max(totals.values()) - min(totals.values()))

    def test_each_dialogue_source_keeps_its_share_of_the_dialogue(self):
        arm = self.sample()["arms"]["80-20"]
        o = sum(words(r) for r in arm if r["source"] == "oasst2-v9")
        t = sum(words(r) for r in arm if r["source"] == "taskmaster1-v9")
        self.assertAlmostEqual(o / (o + t), 0.5, delta=0.05)

    def test_the_holdout_is_fixed_by_the_seed_before_sampling_and_shared_by_every_mix(self):
        one, two = self.sample(seed=9), self.sample(seed=9, mixes=((0.6, 0.4),))
        self.assertEqual([r["id"] for r in one["holdout"]], [r["id"] for r in two["holdout"]])
        self.assertEqual(one["arms"]["60-40"], two["arms"]["60-40"])
        self.assertNotEqual({r["id"] for r in one["holdout"]}, {r["id"] for r in self.sample(seed=10)["holdout"]})

    def test_numbered_copies_and_near_duplicates_are_never_split_between_the_holdout_and_an_arm(self):
        # Taskmaster-1 numbers six edited copies of one conversation #1..#6, and its self-dialogs hold
        # near-copies under different ids (break-test of 5198113): each family is held out whole or not at all.
        def text(seed, n=40):
            return " ".join(f"t{seed}w{j}" for j in range(n))
        families = []
        for f in range(30):
            families.append([dict(id=f"taskmaster1:woz:dlg-{f}#{k}", source="taskmaster1-v9",
                                  group=f"taskmaster1:woz:dlg-{f}#{k}", repeat=1, source_refs=["x"],
                                  text=text(f) + f" edit{k}") for k in range(1, 7)])
        for f in range(30, 60):
            base = text(f)
            families.append([dict(id=f"taskmaster1:self:dlg-{f}-{k}", source="taskmaster1-v9",
                                  group=f"taskmaster1:self:dlg-{f}-{k}", repeat=1, source_refs=["x"],
                                  text=base.replace(f"t{f}w3 ", f"changed{k} ")) for k in range(2)])
        records = [r for fam in families for r in fam] + [book(n, k, 50) for n in range(20) for k in range(40)]
        got = b.sample_arms(records, words)
        held = {r["id"] for r in got["holdout"]}
        self.assertTrue(held)
        for fam in families:
            ids = {r["id"] for r in fam}
            self.assertIn(len(ids & held), (0, len(ids)), sorted(ids))
            for name, arm in got["arms"].items():
                if ids & held:
                    self.assertFalse(ids & {r["id"] for r in arm}, name)
        self.assertEqual(got["report"]["holdout"]["units"], len([f for f in families if {r["id"] for r in f} & held]))

    def test_dialogues_that_share_only_a_short_common_phrase_are_not_joined(self):
        common = " ".join(f"c{j}" for j in range(12))  # a stock opening line, shorter than half of each dialogue
        rows = [dict(id=f"taskmaster1:self:d{i}", source="taskmaster1-v9", group=f"taskmaster1:self:d{i}", repeat=1,
                     source_refs=["x"], text=common + " " + " ".join(f"d{i}w{j}" for j in range(60))) for i in range(5)]
        self.assertEqual(len(b._holdout_units(rows)), 5)

    def test_numbered_copies_with_little_text_in_common_are_one_unit(self):
        # break test of 4fe9b44, H8: every #k family above is also a near-copy, so the tests passed with the id
        # rule removed; Taskmaster-1's edited copies of one id need not share half of their runs
        rows = [dict(id=f"taskmaster1:woz:dlg-x#{k}", source="taskmaster1-v9", group=f"taskmaster1:woz:dlg-x#{k}", repeat=1,
                     source_refs=["x"], text=" ".join(f"k{k}w{j}" for j in range(40))) for k in range(1, 7)]
        self.assertEqual([len(u) for u in b._holdout_units(rows)], [6])

    def test_a_dialogue_contained_in_a_longer_one_is_one_unit_with_it(self):
        # break test of 4fe9b44, H8: the threshold is half of the SHORTER one's runs; family members of one length
        # passed with it taken over the longer one
        short = " ".join(f"s{j}w" for j in range(20))
        rows = [dict(id=f"taskmaster1:self:d{i}", source="taskmaster1-v9", group=f"taskmaster1:self:d{i}", repeat=1,
                     source_refs=["x"], text=text) for i, text in enumerate((short, short + " " + " ".join(
                         f"l{j}w" for j in range(60))))]
        self.assertEqual([len(u) for u in b._holdout_units(rows)], [2])

    def test_a_mix_the_data_cannot_fill_is_refused(self):
        with self.assertRaises(SystemExit):
            self.sample(mixes=((0.5, 0.5),), budget=4000)  # needs 2,000 dialogue tokens; 1,600 are left
        with self.assertRaises(SystemExit):
            self.sample(mixes=((0.99, 0.01),), budget=50000)  # more books than there are
        for bad in (((0.8, 0.3),), ((1.2, -0.2),), ()):
            with self.subTest(mixes=bad), self.assertRaises(SystemExit):
                self.sample(mixes=bad)

    def test_a_corpus_without_books_or_dialogue_is_refused(self):
        with self.assertRaises(SystemExit):
            b.sample_arms([r for r in self.records if r["source"] == "gutenberg-v9"], words)
        with self.assertRaises(SystemExit):
            b.sample_arms([r for r in self.records if r["source"] != "gutenberg-v9"], words)

    def test_the_mix_option_reads_books_slash_dialogue(self):
        self.assertEqual(b.parse_mix("80/20"), (0.8, 0.2))
        self.assertEqual(b.parse_mix("60/40"), (0.6, 0.4))
        for bad in ("80/30", "80", "a/b", "-10/110"):
            with self.subTest(bad=bad), self.assertRaises(SystemExit):
                b.parse_mix(bad)

    def test_the_sample_files_are_written_with_lf_on_windows_too(self):
        # break test of 4fe9b44, H6: the arm files, the holdout and arms.json as Windows would write them
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(remove_scratch, tmp)
        corpus = tmp / "corpus.records.jsonl"
        corpus.write_bytes("".join(json.dumps(r) + "\n" for r in self.records).encode("utf-8"))
        linux = b.write_sample(corpus, tmp / "linux", words, seed=9)
        with WindowsTextWrites(tmp) as w:
            windows = b.write_sample(corpus, tmp / "windows", words, seed=9)
        self.assertEqual((w.changed, crlf_files(tmp)), (0, []))
        self.assertEqual(windows["files"], linux["files"])
        self.assertEqual((tmp / "windows/arms.json").read_bytes(), (tmp / "linux/arms.json").read_bytes())

    def test_the_windows_stand_in_translates_a_text_write_through_a_file_descriptor(self):
        # break test of 9c9c127, H13: the stand-in translated opens by path only, so a _write_records writing its text
        # through os.fdopen on a mkstemp descriptor passed the test above, though Windows would write it CRLF
        tmp, elsewhere = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        self.addCleanup(remove_scratch, tmp)
        self.addCleanup(remove_scratch, elsewhere)
        with WindowsTextWrites(tmp) as w:
            names = []
            for folder in (tmp, elsewhere):
                fd, name = tempfile.mkstemp(dir=folder)
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write("zib\n")
                names.append(name)
        self.assertEqual(w.changed, 1)
        self.assertEqual([Path(n).read_bytes() for n in names], [b"zib\r\n", b"zib\n"])  # under root only

    def test_the_sample_files_and_their_report(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(remove_scratch, tmp)
        corpus = tmp / "corpus.records.jsonl"
        corpus.write_text("".join(json.dumps(r) + "\n" for r in self.records), encoding="utf-8")
        report = b.write_sample(corpus, tmp / "arms", words, seed=9)
        for name in ("holdout", "arm-80-20", "arm-60-40"):
            path = tmp / "arms" / f"{name}.records.jsonl"
            self.assertTrue(path.read_bytes().isascii())
            self.assertEqual(report["files"][f"{name}.records.jsonl"], policy_gate.sha256_file(path))
        self.assertEqual(report["corpus_sha256"], policy_gate.sha256_file(corpus))
        self.assertEqual(json.loads((tmp / "arms/arms.json").read_text(encoding="utf-8")), report)
        self.assertEqual(report["seed"], 9)
        self.assertEqual(report["holdout_fraction"], 0.2)


if __name__ == "__main__":
    unittest.main()
