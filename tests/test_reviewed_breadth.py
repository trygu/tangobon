"""Breadth occurrence evidence: rows on existing sentences, never copies."""
import copy
import hashlib
import json
import sqlite3
from pathlib import Path

import pytest

from tangobon.builder import build_sqlite
from tangobon.reviewed_content import apply_reviewed_content

DATA = Path(__file__).resolve().parents[1] / "data"
SPEC = json.loads((DATA / "reviewed_breadth_content.json").read_text())


@pytest.fixture(scope="module")
def baseline(tmp_path_factory):
    path = tmp_path_factory.mktemp("breadth") / "baseline.sqlite"
    build_sqlite(DATA / "JMdict_e_examp.gz", DATA / "examples.utf.gz", path,
                 jlpt_dir=DATA, supplement_path=DATA / "reading_supplement.tsv")
    return path


def production_chain(conn):
    """The overlays breadth evidence rides on, in production order."""
    for name in ("reviewed_content.json", "reviewed_n4_content.json", "reviewed_n3_content.json",
                 "reviewed_n2_content.json", "reviewed_n1_content.json", "reviewed_b27_content.json",
                 "reviewed_joyo_content.json", "quoted_content.json", "reviewed_sentence_quality.json"):
        apply_reviewed_content(conn, DATA / name, {})


def connection(baseline):
    conn = sqlite3.connect(":memory:")
    with sqlite3.connect(baseline) as source:
        source.backup(conn)
    production_chain(conn)
    return conn


def test_approved_occurrences_stamp_existing_sentences(baseline):
    with connection(baseline) as conn:
        before = conn.execute("SELECT COUNT(*) FROM sentence").fetchone()[0]
        stats = {}
        apply_reviewed_content(conn, DATA / "reviewed_breadth_content.json", stats)
        assert stats["reviewed_occurrences"] == len(SPEC["occurrences"])
        assert stats["reviewed_sentences"] == 0
        # The wrong-pipeline lesson: no sentence copies — the corpus rows stay.
        assert conn.execute("SELECT COUNT(*) FROM sentence").fetchone()[0] == before
        assert conn.execute("SELECT COUNT(*) FROM sentence WHERE sent_id LIKE 'reviewed:breadth:%'").fetchone()[0] == 0
        # Every approved identity carries evidence — whichever overlay wrote
        # it first (a CR chain may already have stamped a shared occurrence).
        for o in SPEC["occurrences"]:
            assert conn.execute("SELECT 1 FROM verified_occurrence WHERE sent_id=? AND entry_ref=? AND lemma=? AND form=? AND reading=?",
                                (o["sent_id"], o["ent_seq"], o["surface"], o["target_form"], o["target_reading"])).fetchone(), o["review_id"]
        # A stamped occurrence resolves its token through the context-readings
        # contract: exactly one verified row, one token, one text occurrence.
        item = SPEC["occurrences"][0]
        resolved = conn.execute(
            "SELECT status,reading FROM sentence_token_readings WHERE sent_id=? AND lemma=? AND form=?",
            (item["sent_id"], item["surface"], item["target_form"])).fetchone()
        assert resolved == ("resolved", item["target_reading"])


@pytest.mark.parametrize("defect", ["unknown_entry", "bad_kana", "stale_sentence",
                                    "unbound_kanji", "missing_token", "duplicate_review"])
def test_invalid_occurrence_rolls_back(baseline, tmp_path, defect):
    spec = copy.deepcopy(SPEC)
    spec["occurrences"] = spec["occurrences"][:2]
    review = json.loads((DATA / spec["source_review"]).read_text())
    review["items"] = [i for i in review["items"] if i["id"] in {o["review_id"] for o in spec["occurrences"]}]
    item = spec["occurrences"][0]
    if defect == "unknown_entry":
        item["ent_seq"] = "0"
    elif defect == "bad_kana":
        item["target_reading"] = "unknown"
    elif defect == "stale_sentence":
        item["text"] = item["text"] + item["surface"]
    elif defect == "unbound_kanji":
        item["focus_kanji"] = "林"
    elif defect == "missing_token":
        pass  # the item is rebuilt below against a sentence with no such token
    else:
        spec["occurrences"][1]["review_id"] = spec["occurrences"][0]["review_id"]
    if defect == "missing_token":
        item["sent_id"] = "68395_231026"  # a real sentence with no matching token
        with connection(baseline) as probe:
            row = probe.execute("SELECT text,translation FROM sentence WHERE sent_id=?",
                                (item["sent_id"],)).fetchone()
        item["text"], item["translation"] = row
        item["target_form"] = item["text"][:2]
        item["surface"] = item["target_form"]
        item["ent_seq"] = "0"
        review["items"] = [dict(id=item["review_id"], original_ja=item["text"],
                                original_en=item["translation"], occurrence_reading=item["target_reading"],
                                target_surface=item["surface"], status="answered")]
    path = tmp_path / "review.json"
    path.write_text(json.dumps(review, ensure_ascii=False))
    spec["source_review"] = str(path)
    spec["review_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False))
    with connection(baseline) as conn:
        before = conn.execute("SELECT COUNT(*) FROM verified_occurrence").fetchone()[0]
        with pytest.raises(ValueError):
            apply_reviewed_content(conn, spec_path, {})
        assert conn.execute("SELECT COUNT(*) FROM verified_occurrence").fetchone()[0] == before
