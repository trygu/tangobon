.PHONY: sync build stats test clean

sync:
	uv sync

build:
	uv run tangobon build \
		--input-jmdict data/JMdict_e_examp.gz \
		--input-examples data/examples.utf.gz \
		--input-jlpt-dir data/ \
		--input-bonus-dir data/bonus/ \
		--input-reading-supplement data/reading_supplement.tsv \
		--input-reviewed-content data/reviewed_content.json \
		--input-reviewed-content data/reviewed_n4_content.json \
		--input-reviewed-content data/reviewed_n3_content.json \
		--input-reviewed-content data/reviewed_n2_content.json \
		--input-reviewed-content data/reviewed_n1_content.json \
		--input-reviewed-content data/reviewed_b27_content.json \
		--input-reviewed-content data/reviewed_joyo_content.json \
		--input-reviewed-content data/quoted_content.json \
		--input-reviewed-content data/reviewed_sentence_quality.json \
		--input-reviewed-content data/reviewed_breadth_content.json \
		--input-reviewed-content data/reviewed_tatoeba_content.json \
		--db output/tangobon.sqlite

stats:
	uv run tangobon stats --db output/tangobon.sqlite

test:
	uv run pytest

clean:
	rm -rf output .venv

app-deck:
	python src/tangobon/prune_app.py
