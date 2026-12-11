# Tangobon (語本)

![Build Database](https://github.com/trygu/tangobon/actions/workflows/build-database.yml/badge.svg)

The word book — a reproducible Japanese lexical and example-sentence database for kanji learning applications.

Tangobon combines dictionary entries, bilingual examples, contextual readings and reviewed lexical evidence in SQLite. Its sibling [Kanjibon](https://github.com/trygu/kanjibon) supplies the character layer (kanji, readings, strokes and level estimates). [Kanji Hanafuda](https://github.com/trygu/KanjiFuda) is a consuming application.

## Architecture

| Layer | Responsibility |
| --- | --- |
| Kanjibon | Character data and character-level estimates |
| Tangobon | Dictionary words, bilingual sentences, lexical bindings and reading evidence |
| Consuming application | Curriculum, approved learning targets, exercise selection and user progress |


```mermaid
flowchart TD
    S["Pinned dictionary and sentence sources"] --> B["Tangobon builder"]
    E["Reviewed editorial overlays"] --> B
    B --> T[("Full Tangobon SQLite")]
    T --> P["Application database derivation"]
    C["Practice catalog and Git history"] --> P
    P --> D[("Tangobon app SQLite")]
    K[("Kanjibon character SQLite")] --> A["Kanji Hanafuda"]
    D --> A
    C --> A
```

Tangobon retains the comprehensive corpus as its source of truth. Reviewed overlays enrich or correct the derived database without modifying upstream snapshots. Importing a sentence does not by itself establish pedagogical suitability.

Two database outputs serve different purposes:

- `output/tangobon.sqlite`: comprehensive database built from pinned sources and editorial overlays.
- `output/tangobon-app.sqlite`: application-specific derivative, preserving the same schema and contract views but retaining only the sentence sets required by the current pruning rules. The word tables remain complete.

The derivative preserves current and historical practice-catalog sentence IDs, reviewed copies, dictionary-fallback reachability, word-target bindings and assessment distractor evidence. It checks that current catalog targets remain present. This is not a claim of complete behavioral parity or of historical coverage beyond the available Git history.

## Sources and provenance

Builds use local pinned inputs, not live downloads. See [data/CHECKSUMS](data/CHECKSUMS), [data/SNAPSHOTS.txt](data/SNAPSHOTS.txt) and [editorial records](data/reviews/).

| Source | Contribution |
| --- | --- |
| EDRDG JMdict_e_examp | Kanji-bearing dictionary surfaces, readings, primary glosses, frequency tags and example links |
| EDRDG examples.utf (Tanaka collection, Tatoeba-fed) | Japanese–English sentence pairs and source token annotations |
| [OpenJLPT](https://github.com/evanclan/OpenJLPT) | Unofficial vocabulary level estimates by word and reading |
| JMnedict extract | Named-entity bindings required by reviewed context |
| Reading supplements and reviewed overlays | Project-curated readings, corrected and new sentence pairs, tokenization and occurrence evidence |
| Tatoeba reviewed content | Additional bilingual examples with retained source attribution metadata |
| Curated bonus phrases | Source-documented quotations, including Drifters catchphrases |

JMdict and OpenJLPT are CC BY-SA 4.0. OpenJLPT includes material from EDRDG, Jonathan Waller's JLPT lists and Tatoeba. Sentence redistribution is subject to the applicable Tatoeba/EDRDG terms; JMnedict has its own EDRDG attribution and licensing requirements. Consult source records and applicable licenses before redistributing any derived database. The MIT software license does not replace upstream data licenses. Source documentation for quotations is not a blanket rights clearance.

## Build and inspect

Python 3.10+ and [uv](https://docs.astral.sh/uv/) are required. The builder uses the Python standard library; it streams the compressed source snapshots.

```sh
make sync
make build       # output/tangobon.sqlite
make stats       # row counts and schema version
make test        # pytest suite
```

Use `make build` for the canonical full editorial build. It explicitly includes the N5–N1, B27, Jōyō, quotation, sentence-quality, breadth and Tatoeba overlays. The CLI accepts repeatable `--input-reviewed-content` arguments; its implicit batch list currently differs from the Makefile (Tatoeba is not included by default).

To derive the application database:

```sh
make app-deck    # output/tangobon-app.sqlite
```

This requires a built full database and a sibling `KanjiFuda` checkout with its practice catalog and Git history. The pruning script uses the catalog, the available history and the full database to compute its keep-set. Preserve these input revisions when reproducing a particular application bundle.

## Editorial enrichment and reading evidence

Dictionary readings and readings of actual occurrences are distinct. Ambiguous dictionary defaults remain NULL unless an explicitly approved supplement fills them; an occurrence approval never changes the global dictionary reading.

The build applies editorial overlays before resolving positional contextual readings. Reviewed content includes authored and corrected sentence pairs, exact dictionary bindings, irregular reading breakdowns, tokenization repairs and Tatoeba examples. Original upstream sentence IDs remain available for historical references when a sentence is superseded; obsolete selection links are retired.

The latest recorded Tatoeba review (batch 10, 11 December 2026) reports 1,226 Tatoeba and 550 CR reviewed copies (1,776 combined). These are editorial-review counts, not counts of every sentence or of application-approved exercises. See the [batch 10 record](https://github.com/trygu/tangobon/commit/3ac4d6db5fbb820672bf84ad3cadfd0341f160c3).

Context readings use exact sentence/token identity, dictionary restrictions and UTF-16 spans. Only resolved rows carry an occurrence reading; ambiguous, unsupported, unbound or unaligned evidence is not silently converted into a guess. Compatible source annotations and reviewed evidence are explicitly distinguished.

## Consumer contract

Current SQLite schema: **`PRAGMA user_version = 1008`**. Check the version before relying on a specific layout. Contract views are the preferred interface; row order is unspecified.


### Physical database schema

The diagram shows the underlying tables and their keys, not the consumer views. Solid lines denote identifying foreign-key relationships; the dashed example link is a logical join on `tanaka_entry`, not a declared foreign key. Dictionary entry references and JSON contextual bindings are logical references, not additional foreign keys.

```mermaid
erDiagram
    word ||--o{ word_kanji : contains
    word ||--o{ word_example : links
    word_example }o..o{ sentence : "joins by tanaka_entry"
    sentence ||--o{ sentence_token : contains
    sentence_token ||--o| token_reading_evidence : resolves
    sentence ||--o{ verified_occurrence : contains
    verified_occurrence ||--o{ occurrence_reading_part : decomposes
    word {
        INTEGER word_id PK
        TEXT ent_seq
        TEXT surface
        TEXT reading
        TEXT gloss
        TEXT ke_pri
        INTEGER freq_band
        INTEGER common
    }
    word_kanji {
        INTEGER word_id PK, FK
        TEXT kanji PK
    }
    word_example {
        INTEGER word_id PK, FK
        TEXT tanaka_entry PK
    }
    sentence {
        TEXT sent_id PK
        TEXT tanaka_entry
        TEXT text
        TEXT translation
    }
    sentence_token {
        TEXT sent_id PK, FK
        INTEGER pos PK
        TEXT lemma
        TEXT form
        TEXT reading
        TEXT entry_ref
    }
    token_reading_evidence {
        TEXT sent_id PK, FK
        INTEGER pos PK, FK
        INTEGER start_utf16
        INTEGER length_utf16
        TEXT status
        TEXT reading
        TEXT bindings_json
        TEXT provenance_sha256
        TEXT evidence_kind
    }
    context_dictionary_reading {
        TEXT entry_ref PK
        TEXT spelling PK
        TEXT reading PK
        TEXT source_sha256
        INTEGER search_only
    }
    verified_occurrence {
        TEXT sent_id PK, FK
        TEXT entry_ref PK
        TEXT lemma PK
        TEXT lemma_reading
        TEXT form PK
        TEXT reading PK
        TEXT provenance_sha256
    }
    occurrence_reading_part {
        TEXT sent_id PK, FK
        TEXT entry_ref PK, FK
        TEXT lemma PK, FK
        TEXT form PK, FK
        TEXT reading PK, FK
        INTEGER pos PK
        TEXT written_part
        TEXT reading_part
        TEXT kind
    }
    jlpt_word {
        TEXT word PK
        TEXT reading PK
        INTEGER level
        TEXT jmdict_id
        TEXT openjlpt_id
    }
    bonus_phrase {
        TEXT phrase_id PK
        TEXT set_name
        TEXT era
        TEXT speaker
        TEXT phrase
        TEXT reading
        TEXT show
        TEXT context
        TEXT source
        INTEGER verified
    }
```

The `word` table additionally enforces uniqueness of `(ent_seq, surface)`. `jlpt_word.jmdict_id` can be joined to `word.ent_seq` where available; `context_dictionary_reading` supports contextual bindings by entry, spelling and reading. Neither is a declared foreign key. Bonus phrases are standalone records.

### Contract views

| View | Columns |
| --- | --- |
| `kanji_words` | kanji, surface, reading, gloss, ke_pri, ent_seq, freq_band, common |
| `word_sentences` | word_id, surface, sent_id, text, translation |
| `sentence_tokens` | sent_id, pos, lemma, form, reading, entry_ref |
| `sentence_token_readings` | sent_id, pos, lemma, form, sentence_text, start_utf16, length_utf16, status, reading, bindings_json, provenance_sha256, evidence_kind |
| `context_dictionary_readings` | entry_ref, spelling, reading, source_sha256, search_only |
| `verified_occurrences` | sent_id, entry_ref, lemma, lemma_reading, form, reading, provenance_sha256 |
| `occurrence_reading_parts` | sent_id, entry_ref, lemma, form, reading, pos, written_part, reading_part, kind |
| `jlpt_words` | word, reading, level, jmdict_id, openjlpt_id |
| `bonus_phrases` | phrase_id, set_name, era, speaker, phrase, reading, show, context, source, verified |

The schema is defined in [builder.py](src/tangobon/builder.py). The underlying tables retain word/kanji and word/example relationships, sentence tokens, positional evidence and occurrence parts.

- `freq_band` parses JMdict's nf## tags (1 is most common); untagged words have NULL. `common` is 1 for the supported commonness tags and 0 otherwise. These are lexical ranking signals, not curriculum rules.
- Raw token readings can describe lemmas rather than inflected occurrences. Use resolved positional evidence for contextual ruby; validate sentence identity and spans.
- JLPT vocabulary estimates are unofficial, attach to a (word, reading) pair and use 5 = N5, 1 = N1. A level-fit filter for N4 and easier is `level >= 4`. Kana-only entries may exist in the JLPT view but are not in the kanji-bearing word table.
- IDs are opaque join keys. Provenance hashes bind records to evidence; they do not certify linguistic correctness or reviewer identity.

### Examples

```sql
-- Candidate words ranked by dictionary frequency signals
SELECT surface, reading, gloss, freq_band, common
FROM kanji_words
WHERE kanji = '学'
ORDER BY common DESC, freq_band IS NULL, freq_band, ent_seq, surface
LIMIT 20;

-- Bilingual examples for a word
SELECT sent_id, text, translation
FROM word_sentences
WHERE surface = '学生';

-- Resolved contextual readings for a sentence
SELECT form, reading, start_utf16, length_utf16, evidence_kind
FROM sentence_token_readings
WHERE sent_id = '1660875_2312937' AND status = 'resolved'
ORDER BY pos;

-- Vocabulary level depends on reading
SELECT word, reading, level FROM jlpt_words WHERE word = '明日';
```

## Validation and limitations

The [tests](tests/) cover snapshot imports, contract views, exact dictionary/occurrence binding, malformed overlay rejection and rollback, preservation of dictionary defaults, and reading evidence. [CI](.github/workflows/build-database.yml) builds and tests the database.

The database intentionally retains only the primary dictionary gloss, excludes kana-only dictionary surfaces, and does not preserve raw Tanaka B-lines or their analysis flags. Source token annotations and translations are not guaranteed error-free. Verified lexical evidence is not equivalent to approved pedagogy. Application-level selection, rendering and historical journal compatibility must be verified by the consuming application.

For earlier editorial batches, quotation preparation, reading-resolution decisions and tokenization repairs, see [historical technical notes](docs/editorial-history.md). These notes are preserved as historical records rather than the current schema or build specification.
