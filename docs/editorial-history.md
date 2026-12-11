# Historical editorial and technical notes

Archived from the README at the 11 December 2026 state. These are historical implementation notes; schema numbers, counts and build descriptions below refer to their original stages, not the current contract. See [README](../README.md) for current documentation.

# Reviewed sentence content

`make build` applies `data/reviewed_content.json` after the pinned snapshots and
reading supplement. The exact source review is retained under `data/reviews/`
and verified by SHA-256; all 25 approved answers must match their final Japanese,
English and occurrence reading. This adds 23 stable `reviewed:` sentence IDs,
corrects two existing English/token pairs, and leaves dictionary readings intact.
An approved occurrence does not choose a global default for an ambiguous word.
It does not alter the upstream snapshots. Schema1006 adds the lexical contracts
below; the original sentence identities remain unchanged.

Every new target has exactly one occurrence, an exact dictionary entry and kana
reading, and ordered context tokens covering every kanji. Context transcription
is explicit dictionary-bound enrichment, not an additional human linguistic
review. Stale corrections, conflicting bindings and incomplete annotations fail
the editorial pass atomically. `uv run pytest tests/test_reviewed_content.py`
checks actual snapshot imports plus rejected malformed overlays and rollback.

The N4 batch is `data/reviewed_n4_content.json`, backed by the normalized N4
review and original mixed submission under `data/reviews/`. `make build` applies
N5 then N4; `--input-reviewed-content` is repeatable for explicit batch selection.
The supplied revised N5 answers are retained for provenance but are not imported.
CR026's approved normalization is 回らない/まわらない, with dictionary lemma
回る/まわる. Target form/reading fields also preserve 進んでいる/すすんでいる
separately from 進む/すすむ. All dictionary defaults remain unchanged.

The N3 batch is `data/reviewed_n3_content.json`: 161 sentence pairs, CR050–CR210.
`make build` applies N5, N4, then N3 (208 new reviewed sentences in total).
The unchanged complete submission and normalized applied answers are retained
under `data/reviews/`; hashes distinguish source from application. Twenty
authorized shortened sentences fit the existing 26-character app limit. CR199
uses the approved single-occurrence 粒 replacement. Seven changed targets are
rebound to their actual written forms/readings; counters retain their dictionary
lemma separately from the full occurrence. Context readings are agent
transcriptions, not a claim of another human review.

`uv run pytest tests/test_reviewed_n3.py` verifies the real snapshot import,
exact occurrences, previous batches and unchanged dictionary defaults. The app
also needs exact verified irregular-reading breakdowns; import success alone
does not prove selectable exercises or safe ruby. The proposed 68-character
N3→N1 move was withdrawn and is not encoded here.

## Verified occurrence contract (schema1006)

`verified_occurrences` exposes `sent_id, entry_ref, lemma, lemma_reading, form,
reading, provenance_sha256`. `occurrence_reading_parts` exposes that exact
occurrence identity plus `pos, written_part, reading_part, kind`. The ordered
parts must concatenate to the complete written form and occurrence reading.
The 22 nontrivial N3 breakdowns are input data, not application source code.

The N2 batch is `data/reviewed_n2_content.json`: 141 approved pairs covering
146 focus-kanji paths (CR131–CR271, distinct N2 sentence identities). Both
`make build` and the default CLI include it. Original submitted bytes are kept
under `data/reviews/`; normalized review records explicitly use corrected pairs
where supplied and rebind changed occurrence forms/readings. N2 sentence text
is at most 23 characters; this does not change consuming applications' generic
length policies. `tests/test_reviewed_n2.py` checks prior batches, exact target
evidence and the transitive 慰める / rainbow 虹 entry bindings. No character
level mapping or reference-only policy is changed by this batch.

These contracts record lexical evidence only. They carry no focus-character
curriculum, learner level, fallback permission or reviewer-specific rule.
Consuming apps own pedagogical suitability. IDs are opaque join keys; changing
a reviewer's name or ID spelling must not change lexical validity or selection.
The provenance digest links evidence to retained review material without granting
runtime privileges. `tests/test_verified_occurrences.py` checks opaque IDs,
changed reviewer metadata, exact-entry binding and atomic rejection of malformed
parts. Import success alone does not establish lesson suitability.
# Quotation sentence integration (26 October 2026)

`data/quoted_content.json` prepares 12 of the existing Drifters source quotations
as ordinary `word_sentences`, `sentence_tokens` and `verified_occurrences` rows.
It uses the existing generic editorial importer and exact dictionary entries;
there is no source-name branch or app curriculum in the pipeline. Both `make
build` and the default CLI build include this batch and the N5/N4/N3 batches.

`data/reviews/drifters-lexical-2026-10-26.json` records source attribution,
translations, lexical preparation and exclusions. This is agent preparation
of the user-selected quotations, not a human linguistic or rights sign-off.
The original 14 quotations remain; bath-command reading annotations were corrected
on26 October, with the prior source hash and correction history retained in the
lexical preparation record. Two repeated-target
phrases are excluded from quiz occurrence preparation; the long ending chant
is available lexically but remains subject to the app's ordinary length limit.
Pedagogical approvals and priority remain in the consuming app's catalog.


## Position-bound contextual readings (schema1007)

`sentence_token_readings` extends raw tokens with full sentence text, UTF-16
start/length, resolution status, nullable occurrence reading, bindings_json,
provenance_sha256 and evidence_kind. Identity is (sent_id,pos). Raw corpus
annotations stay separate: they may be lemma readings, not occurrence readings.
Resolution runs after overlays, using pinned JMdict spelling/reading restrictions
and sense POS. Supported inflections live in the data builder; there is no
standalone-form shortcut. Ambiguous/unsupported/unbound/unaligned rows carry no
resolved reading. Compatible corpus annotations are distinguished from reviewed
positional/target evidence; compatibility is not expert linguistic acceptance.

`context_dictionary_readings` exposes supporting entry/spelling/lemma-reading
pairs and source identity. Multiple entries with the same occurrence reading
retain all bindings. `data/context_reading_reviews.json` uses input schema2:
every positional payload must exactly match one canonical `approved_occurrences`
record in a hash-checked review file. Missing, duplicate, unused or mismatched
approvals fail the build; historical packets alone grant no import authority.
Sentence/token/dictionary identity and conflicting target evidence remain checked.
This is lexical evidence, not curriculum approval. Review-file hashes establish
consistency with the committed record, not reviewer authenticity or correctness.

Original compressed downloads are unchanged. The generated database is a curated
derivative: reviewed tokenizations can replace generated `sentence_token` rows.
The original analysis remains recoverable through `expected_tokens`, review/git
history and rebuilding from the snapshots. `source_annotation` describes the
input token annotation, which may include such editorial corrections; it does
not assert that every generated token is an untouched upstream corpus annotation.

The small data/context_named_entities.json extract retains12 exact JMnedict
entries needed by existing reviewed sentences (田中/豊能), including alternative
readings, official source URL and snapshot hash. Names use jmnedict: identifiers;
source annotations disambiguate them. JMnedict is an EDRDG dictionary and its
licence/attribution requirements apply. Builds use only pinned local inputs.
Approved N2/N3 Japanese/English pairs stay unchanged. Some authored context tokens
are segmented/rebound correctly (三/十/度,旅行/中,面接/用,お腹,ご飯).

Consumers require resolved status, validate complete sentence identity and exact
spans, and omit the quiz target. Missing evidence is a coverage gap, never a
reason to use an unrelated pronunciation. Target-side reading derivation in a
consumer is outside this contextual-reading migration.

Search-only kana forms remain in `context_dictionary_readings` with their
`search_only` flag. They are excluded from automatic standard-display candidates,
not declared impossible; explicit compatible source or reviewed evidence can select
them. Direct dictionary lemma entries constrain resolution before inverse morphology,
so a noun such as 回 cannot acquire an unrelated verb-stem reading from 回る.
A nominal genitive の preserves its bound noun/pronoun/counter reading. A known
invalid binding can be recorded as `unresolved_binding`; it stays without ruby
until properly corrected and cannot silently fall back to dictionary guessing.

### Reviewed sentence supersession

An editorial sentence may include `supersedes: {sent_id, text, translation}`,
matched exactly against its hash-verified source review and the original corpus
pair. The build retires all word/example links to that old pair and adds the
replacement under a new reviewed identity. Original sentence/token rows remain
for historical encounters; new selection through `word_sentences` cannot return
the rejected pair. Validation and retirement share the overlay savepoint, so a
stale final item rolls back earlier changes. No schema or runtime policy change.
The 27 October 2026 sentence-quality batch corrects four B32 pairs (夕飯, 洗濯,
乗客 and figurative 畑); its provenance is in `data/reviews/`.

Normalized dictionary bindings aggregate `search_only` deterministically: a
binding is search-only only if every compatible attestation of the same entry,
spelling and normalized reading is search-only. This prevents rebuilds from
flipping metadata based on set iteration order when kana variants normalize to
the same reading. No spellings, entries or pronunciations are merged across keys.

### Reviewed tokenization repairs

`data/reviewed_tokenizations.json`, when present beside the dictionary snapshot,
uses the same hash-verified editorial overlay and is applied before positional
context readings in every build entry point. Each repair guards the exact
sentence/translation and complete ordered source token snapshot. Replacement
forms must preserve written content and alignment; changed kanji tokens require
an explicit dictionary entry. The overlay is atomic, including token statistics.
The 28 October repair splits only the interrogative 何 + か in the reviewed fire
question. Lexical 何か (“something”) elsewhere is unchanged. Source snapshot files
are never edited; the corrected built tokens and positional review retain the
same sentence identity. This adds no schema or app runtime rule.

Ichidan verbs support the bounded negative `ないで` form, preserving dictionary
entry/spelling restrictions and existing ambiguity/source-annotation checks.
Other conjugation classes are unchanged. Grammar reference: Japan Foundation
Irodori Elementary2 Lesson4, L4-22:
https://www.irodori.jpf.go.jp/assets/data/elementary02/pdf/Z_L04.pdf
The reviewed washing-machine display choice is sentence-specific; its alternate
reading remains valid elsewhere.

The malformed32135_194961 sentence found during this review already has no
word/example links in the pinned snapshot and is therefore absent from new
selection. No unused retirement mechanism is introduced; the original corpus
row remains a separately tracked content-review item.
