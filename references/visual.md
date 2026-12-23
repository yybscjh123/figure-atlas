# From material to references

## Plan the comparisons locally

Before retrieval, read the actual material. Record the claim, constraints and an edge list or the comparisons a reader needs. Translate vague style requests into concrete roles. An author may ask for a "Nature-style spatial model" when the design problem is showing where features merge and which coordinates align. A strong diagram from another field can solve the first problem.

Create a project-local JSON file using [plan.json](plan.json). Replace the sample, including its roles, for every task. A bilingual agent should turn Chinese or other local language material into generic English search concepts. Never paste a private brief into a web search. No patient information, client identifiers or unpublished titles in requests. In a blind control, follow the assigned access condition.

| Field | How to choose |
|---|---|
| `role`, `need` | Unique lower-case slug for a design problem and a specific question for visual review, in the user's language. |
| `patterns` | Ordered structural preferences from `--catalog`. Choose hero for an overview, results for a measured plate. Section is a hard filter derived from these patterns. |
| `topics`, `discipline` | Choose up to five catalog topics. Optional discipline narrows the pattern query, while topic matches may come from other disciplines. |
| `concepts` | Group synonymous phrases into sets. Give distinct ideas separate sets, e.g. one for spatial localization and one for multimodal integration. Matching both counts more than repeating synonyms. |
| `terms`, `cues`, `avoid` | Local English words or phrases for subject, visual operations and exclusions. Use hard exclusions sparingly. Supply terms, cues or concepts. |
| `aspect`, `colors` | Optional width/height and palette families. Use these as weak preferences only. |
| `public_terms` | Optional common public words (lowercase a–z, 3–32 letters). In deep mode, only two-letter prefixes and numeric chunk IDs go to the gallery, alongside the catalog-derived paths. Omit for sensitive projects. |

Check the structural question for each role. For a drug study, a good mechanism candidate makes the proposed link visible among measured effects. For a database, look for a specific evidence record that survives merging. For matched plots, prioritize shared coordinates and scales when justified. Avoid treating any journal's name as an aesthetic specification.

## Retrieve and open

Run from the repository root or replace `scripts/` with its absolute path. Write all generated files under the user's working project. Use a new output folder per round. Python 3.10+ suffices for metadata. Image verification and sheets require Pillow 9.1+.

```sh
python scripts/scout.py --catalog
python scripts/scout.py plan.json --cache work/cache --out work/candidates.json --limit 10
python scripts/acquire.py work/candidates.json --out work/one --per-role 2 --attempts 6
python scripts/plates.py work/one/review.json --out work/one/board
```

- Inspect `candidates.json` for each role's pool, matched phrases and request failures. Search uses the public [CNS index](https://github.com/daydayup-xq/cns-paper-figure-gallery). It combines topic and visual-pattern shards, one record per DOI within a role. Use `--deep --chunks 3` for less common subjects with explicit public terms. Use `--refresh` for fresh data, or `--offline` for cached shards. Reuse the same cache for both passes.
- The metadata score combines preferred structure, distinct concepts, title and caption terms, visual cues, discipline, aspect and color. The score and "mixed" flag describe metadata overlap. They do not prove the image actually shows a mechanism or is a good example. A gallery caption may describe the whole paper.
- The downloader checks image bytes and records each attempt in `review.json`. Add `--local layout=sample.png` for a user-supplied image. For completely local work give the downloader a JSON file containing `{"items":[]}`, add `--offline` and repeat `--local ROLE=FILE`. Skip online scouting. Preserve local source filenames without publishing them.
- Add `--anchor sample.png` to the sheet command to compare available images with a user example. Each unique image receives a code on a contact sheet. The score in `plates.json` combines coarse spatial ink distribution (55%), non-paper color overlap (30%) and aspect (15%). It may favor blank space or a similar palette. Compare only after checking function and legibility. Do not auto-select by this score.
- Open the sheet PNGs. For promising references open the original files under the review directory using each row's `path`. Inspect relevant panels at a readable scale. PDFs and complex diagrams may need zooming. Metadata, a download receipt and a contact sheet alone do not count as examining the original.

## Decide and retry

Ask whether a reader can follow the intended operation from the image alone. Compare reading order, alignment, evidence hierarchy, typography at final size and one likely misreading. Pick by role, even across search categories. For example, a sequence model's parallel tracks may teach a merge while its unrelated annotation density should be discarded. A broad paper topic never overrides what the panels actually display.

Keep a short source ledger with this information for each examined original.

| Source and figure / panel | Role it actually solves | Specific visible evidence | Borrow | Reject or adapt |
|---|---|---|---|---|
| DOI, page or user file, batch and code | Which reader question | Concrete spatial arrangement | One transferable choice | What clashes with this brief |

For a reusable, auditable ledger run `python scripts/decide.py work/one/board/plates.json --init work/one/choices.json`. Fill in observations only after viewing originals, then use `--choices work/one/choices.json --out work/one/ledger.json` on the same board. The checker validates reported decisions and provenance. It cannot verify human attention. List external sources with their own URLs separately. Never label an independent web image as a gallery find.

When the first batch misses a role, refine its concepts or search for the same visual operation in another discipline. To continue past earlier attempted images run

```sh
python scripts/acquire.py work/candidates.json --after work/one/review.json --out work/two --per-role 2 --attempts 6
python scripts/plates.py work/two/review.json --out work/two/board
```

Initialize and fill the second board's choices separately. To check coverage across the whole project, combine the boards in one report.

```sh
python scripts/decide.py work/one/board/plates.json --choices work/one/choices.json --batch work/two/board/plates.json work/two/choices.json --out work/ledger.json
```

Use the same role label across rounds for the same need. Repeat `--batch BOARD CHOICES` for more rounds. Codes restart on each board. A changed board requires fresh decisions. Counts of examined and selected images deduplicate identical pixels across batches. Coverage counts only `use` entries by target role, even when the source was found under a different role. For a rejection, enter `observed` and `avoid`. For a selection also specify `borrow`. Keep unexamined images marked `unseen`.

Use approved publisher, author or open-access pages and supplied references for remaining gaps. Respect access controls. If the gallery host is unreachable, retrieve the corresponding public JSON paths through GitHub and store them under the cache using the path after `api/v1/search/`, then run offline. If no originals open, say so, develop two independent thumbnails and proceed when the evidence allows. Keep downloaded art and private materials out of published packages.
