"""The deal-deck derivation: prune the maximalistic database to what the
app ships (docs/kanjifuda/docs/tangobon-slimdown-plan.md).

The keep-set, in layers:
1. THE DEAL LAYER — the catalog's verified sentences (their sentence rows,
   tokens, occurrence rows, reading parts) + the fallback's reachable set
   (every sentence reachable via word_kanji -> word_example -> sentence for
   any kanji — the dictionary-fallback's browsing universe).
2. THE HISTORY LAYER — every sentence ever shipped in any committed
   practice-catalog.json (the union over the catalog's git history) + every
   reviewed: copy + the CR-era originals: a saved journal references
   sentences from every earlier era, and a due review for an old card must
   never hit an empty row (the user's ruling: larger and safe, not small
   and unsafe).

Everything else (the unreachable corpus) leaves the derivative. The
contract views, the schema and the user_version stay identical; only the
row sets differ. The result is deterministic from its inputs.
"""
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT.parent / "KanjiFuda"
SRC = ROOT / "output" / "tangobon.sqlite"
DST = ROOT / "output" / "tangobon-app.sqlite"
CATALOG = APP / "Resources" / "data" / "practice-catalog.json"
KANJI_DB = APP / "Resources" / "data" / "kanjidic2.sqlite"


def catalog_history_ids():
    """Every sentence_id ever shipped in any committed catalog."""
    ids = set()
    log = subprocess.check_output(
        ["git", "-C", str(APP), "log", "--format=%H", "--",
         "Resources/data/practice-catalog.json"], text=True)
    for commit in log.splitlines():
        try:
            blob = subprocess.check_output(
                ["git", "-C", str(APP), "show", f"{commit}:Resources/data/practice-catalog.json"],
                text=True)
            for sid in json.loads(blob)["targets"]:
                ids.add(sid["sentence_id"])
        except Exception:
            continue  # a pre-catalog commit without the file
    return ids


def main():
    import tempfile, shutil, os
    # Work on a temp copy, then atomically move to the destination.
    tmp = Path(tempfile.mktemp(suffix="-appdeck.sqlite"))
    shutil.copyfile(SRC, tmp)
    db = sqlite3.connect(tmp)
    cur = db.cursor()

    catalog = json.loads(CATALOG.read_text())
    shipped_ids = {t["sentence_id"] for t in catalog["targets"]}
    history_ids = catalog_history_ids()
    reviewed_ids = {r[0] for r in cur.execute(
        "SELECT sent_id FROM sentence WHERE sent_id LIKE 'reviewed:%'")}
    keep = shipped_ids | history_ids | reviewed_ids
    print(f"keep-set: {len(shipped_ids)} shipped + {len(history_ids)} historical "
          f"+ {len(reviewed_ids)} reviewed = {len(keep)} sentences")

    # The fallback's reachable set: every sentence with a word link from
    # any kanji in word_kanji (the fallback's browsing universe).
    reachable = {r[0] for r in cur.execute(
        "SELECT DISTINCT s.sent_id FROM word_example we "
        "JOIN word_kanji wk ON wk.word_id = we.word_id "
        "JOIN sentence s ON s.tanaka_entry = we.tanaka_entry")}
    keep |= reachable
    print(f"keep-set after the fallback universe: {len(keep)} sentences")

    # THE WORD-TARGETS' BINDING SENTENCES: the word approvals' resolved
    # bindings live in sentence_token_readings rows — their sentences must
    # stay or the word approvals lose their evidence.
    for t in catalog.get("word_targets", []):
        for (sid,) in cur.execute(
            "SELECT sent_id FROM sentence_token_readings WHERE lemma=? AND form=? "
            "AND reading=? AND status='resolved'", (t["surface"], t["surface"], t["reading"])):
            keep.add(sid)
    print(f"keep-set after the word-target bindings: {len(keep)} sentences")

    # THE ASSESSMENT DISTRACTORS' SENTENCES: the assessment identities bind
    # through three paths — (a) the context_dictionary_readings rows by
    # (entry, spelling, reading), (b) the verified_occurrence rows by
    # (entry, form, reading), and (c) the resolved sentence_token_readings
    # rows for the FORM whose bindings' context_dictionary rows exist. The
    # sentences carrying (a)'s spellings, (b)'s occurrences and (c)'s
    # resolved rows must ALL stay or the assessment targets lose their
    # bound paths (the same three paths content_boundary verifies).
    for d in catalog.get("distractors", []):
        # (a) the sentences carrying the spelling: the form's tokens
        for (sid,) in cur.execute(
            "SELECT DISTINCT sent_id FROM sentence_token WHERE form=?", (d["form"],)):
            keep.add(sid)
        # (b) the verified occurrence rows
        for (sid,) in cur.execute(
            "SELECT DISTINCT sent_id FROM verified_occurrence WHERE entry_ref=? AND form=? AND reading=?",
            (d["entry_ref"], d["form"], d["answer"])):
            keep.add(sid)
        # (c) the sentences whose resolved token readings bind the form
        for (sid,) in cur.execute(
            "SELECT DISTINCT sent_id FROM sentence_token_readings WHERE form=? AND status IN ('resolved','ambiguous')",
            (d["form"],)):
            keep.add(sid)
    print(f"keep-set after the assessment identities: {len(keep)} sentences")

    # THE PRUNE: drop the unreachable sentences and their dependents, in
    # FK-less dependency order (the reading parts before the occurrences
    # they belong to, the tokens before the sentences they annotate).
    cur.execute("CREATE TEMP TABLE keep_sent (sent_id TEXT PRIMARY KEY)")
    cur.executemany("INSERT INTO keep_sent VALUES (?)", [(s,) for s in keep])

    # Drop the sentences not in the keep-set. The FK-less schema means the
    # dependent rows are dropped by the same ID joins, in order.
    for table in ("occurrence_reading_part", "token_reading_evidence",
                  "verified_occurrence", "sentence_token", "sentence"):
        n = db.execute(f"SELECT COUNT(*) FROM {table} WHERE sent_id NOT IN (SELECT sent_id FROM keep_sent)").fetchone()[0]
        cur.execute(f"DELETE FROM {table} WHERE sent_id NOT IN (SELECT sent_id FROM keep_sent)")
        print(f"  {table}: {n:,} unreachable rows dropped")

    # The word tables stay WHOLE: the dictionary lookups read words by
    # surface/kanji for every kanji in the seed (the deal path's level gates
    # and the fallback browse broadly). The words are 17 MB — the prune's
    # win is the sentences and their evidence.
    cur.execute("DELETE FROM word_example WHERE tanaka_entry NOT IN "
                "(SELECT tanaka_entry FROM sentence)")

    # The vacuum: compact the file.
    db.commit()
    cur.execute("VACUUM")
    db.close()
    DST.unlink(missing_ok=True)
    os.rename(tmp, DST)
    out = sqlite3.connect(f"file:{DST}?mode=ro", uri=True)
    sentences = out.execute("SELECT COUNT(*) FROM sentence").fetchone()[0]
    tokens = out.execute("SELECT COUNT(*) FROM sentence_token").fetchone()[0]
    evidence = out.execute("SELECT COUNT(*) FROM token_reading_evidence").fetchone()[0]
    occurrences = out.execute("SELECT COUNT(*) FROM verified_occurrence").fetchone()[0]
    uv = out.execute("PRAGMA user_version").fetchone()[0]
    size = DST.stat().st_size
    out.close()
    print(f"the deal deck: {sentences:,} sentences, {tokens:,} tokens, "
          f"{evidence:,} evidence rows, {occurrences:,} occurrences, "
          f"user_version {uv}, {size/1e6:.1f} MB")
    # The sanity gates: the contract views exist and the targets resolve.
    check = sqlite3.connect(f"file:{DST}?mode=ro", uri=True)
    for view in ("kanji_words", "word_sentences", "sentence_token_readings",
                 "verified_occurrences", "context_dictionary_readings"):
        n = check.execute(f"SELECT COUNT(*) FROM {view}").fetchone()[0]
        print(f"  view {view}: {n:,} rows")
    catalog = json.loads(CATALOG.read_text())
    missing = 0
    for t in catalog["targets"]:
        n = check.execute("SELECT COUNT(*) FROM sentence WHERE sent_id=?",
                          (t["sentence_id"],)).fetchone()[0]
        if n == 0: missing += 1
    print(f"  the catalog targets missing from the deal deck: {missing}")
    if missing: raise SystemExit("PARITY FAILURE: the deal deck is missing shipped targets")
    check.close()


if __name__ == "__main__":
    main()
