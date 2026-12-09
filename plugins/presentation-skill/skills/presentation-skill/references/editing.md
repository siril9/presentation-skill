# Editing Existing Decks

Use this flow when you have a `.pptx` that you did not generate from an outline, and you need to update or redesign it cleanly.

## Preserve First

Inspect a standalone reference deck before editing it:

```bash
python3 scripts/present.py inspect \
  --input /absolute/path/deck.pptx \
  --output /absolute/path/reference_deck_manifest.json
```

Omit `--output` to print the manifest directly to stdout. The manifest records stable PowerPoint slide and shape IDs, object types, editability, geometry/style/text hashes, and alt text.

For narrow text, table cell, or alt-text edits, author a typed `reference_deck_patch_v1` plan against those IDs and apply it with non-regression checks:

```bash
python3 scripts/present.py patch \
  --input /absolute/path/deck.pptx \
  --patch /absolute/path/patch.json \
  --output /absolute/path/deck_v2.pptx \
  --report /absolute/path/patch_report.json
```

Registered actions enforce text and alt-text preconditions to reject stale plans. The patch writes a new deck and verifies that untouched object identity, geometry, style, and text remained unchanged.

For a paragraph with mixed formatting, a text or table-cell patch can change a span inside one existing run while leaving the other runs in place. The CLI rejects edits across styles and insertions at an ambiguous style boundary before writing a deck. Apply the edit directly in PowerPoint when it changes the style boundaries.

## Four Tools, Four Levels

1. `present.py inspect` and `present.py patch` (`scripts/reference_deck.py`): guarded, preserve-by-default object patches.
2. `scripts/edit_deck.py`: broader `python-pptx` edits for literal find-replace or slide deletion.
3. `scripts/unpack_pptx.py` + `scripts/clean_unpacked.py` + `scripts/pack_pptx.py`: XML-level package edits.
4. Outline extraction and rebuild (`present.py extract-outline --format outline` + `present.py finalize` or workspace build): structural or stylistic redesigns.

Pick the lowest-level tool that solves the task cleanly.

## Use `edit_deck.py` For

- Replacing literal strings across every shape, table cell, and speaker note (`replace-text`). Charts, SmartArt, and slide-master text are not covered; see the gap list below.
- Listing slide titles to confirm indexes before a destructive operation (`list-slides`).
- Dropping a slide by 1-based index (`delete-slide`).
- Small literal text tweaks on a deck without an outline.

```bash
python3 scripts/python_runtime.py scripts/edit_deck.py list-slides --input deck.pptx
python3 scripts/python_runtime.py scripts/edit_deck.py replace-text \
  --input deck.pptx --output deck_v2.pptx \
  --find "Q3 2025" --replace "Q4 2025"
python3 scripts/python_runtime.py scripts/edit_deck.py delete-slide \
  --input deck.pptx --output deck_trim.pptx --index 3
```

### Output Safety (Applies to `replace-text` and `delete-slide`)

Both subcommands refuse to clobber files by default:

- If `--output` already exists, pass `--overwrite` or the script exits `3`.
- If `--output` resolves to the same path as `--input`, the script refuses and exits `3`. Point `--output` at a different file. Passing `--overwrite` does not unlock same-path writes, because a partial save would corrupt the source deck.

### What `replace-text` Scans

Matches run at the text-run level to preserve formatting. A match split across two runs (for example, mid-word styling changes) will not be caught.

Covered:

- Every shape text frame on every slide.
- Every cell text frame in every table (including tables inside group shapes).
- Group shapes recursively.
- Speaker notes on each slide.

Not covered (use `unpack_pptx.py` plus XML edits if needed):

- Chart titles, axis labels, data labels, and chart data.
- SmartArt diagram text.
- Slide master and slide layout text (such as inherited footer placeholders).

Run `list-slides` after a replacement and run QA afterward.

### `--require-match` on `replace-text`

By default, `replace-text` exits `0` even when zero occurrences are found (the output file is still written as a copy). Pass `--require-match` to exit `4` and skip writing the output when the search string produces no matches.

```bash
python3 scripts/python_runtime.py scripts/edit_deck.py replace-text \
  --input deck.pptx --output deck_v2.pptx \
  --find "Q3 2025" --replace "Q4 2025" \
  --overwrite --require-match
```

Notes on `delete-slide`: the slide `sldId` is removed from `sldIdLst` and its relationship is dropped. The slide XML part remains as an orphan ignored by PowerPoint.

## Use Outline Extraction and Rebuild For

- Layout changes (split panels, comparison slides, timelines, native charts, or scientific figures).
- Style or palette changes, font swaps, or composition grammar changes.
- Adding slides that participate in the skill design system.
- Bringing an existing deck under source control (`outline.json`).

Extract a rebuildable `outline.json` directly from an existing deck:

```bash
python3 scripts/present.py extract-outline \
  --input /absolute/path/deck.pptx \
  --format outline \
  --style-preset executive-clinical \
  --output /absolute/path/outline.json

python3 scripts/present.py validate \
  --outline /absolute/path/outline.json \
  --strict
```

Use `--format markdown` or `--format json` only when you want a raw slide-text inspection dump rather than a rebuildable `outline.json`.

Extraction recovers supported text, tables, and notes. A titled slide with one standalone clustered bar, clustered column, or standard line chart can also recover editable chart data. Extraction reads the PowerPoint chart cache and retains the series names, numeric values, and text-category order. The rebuild writes the recovered data to a new embedded workbook, keeps horizontal or vertical bar direction, and applies the selected preset to the chart appearance. Consult the source deck for chart titles, axis settings, units, markers, and number formats you need to restore.

Slides with grouped, stacked, combined, or multiple charts, charts alongside other body content, or incomplete chart data need manual recovery. The extractor identifies affected slides on stderr and in the outline's `extraction_warnings` array. Resolve those warnings and compare the recovered content with the source before rebuilding.

After refining `outline.json` (for example, assigning richer variants and verifying facts), build and verify it with `present.py finalize`, or seed a reusable workspace with:

```bash
python3 scripts/present.py init \
  --workspace /absolute/path/decks/my-redesign \
  --title "Redesigned Deck" \
  --source-outline /absolute/path/outline.json \
  --reference-pptx /absolute/path/deck.pptx
```

## Style-Inspired Redesign (`extract-style`)

When you want a new source-driven deck inspired by an existing PPTX (or a folder of reference decks), extract measurable style signals first instead of cloning slide XML:

```bash
python3 scripts/present.py extract-style \
  --input /absolute/path/template.pptx \
  --output /absolute/path/decks/my-deck/style_extract_report.json \
  --markdown-report /absolute/path/decks/my-deck/style_extract_report.md \
  --design-brief-fragment /absolute/path/decks/my-deck/style_extract_design_brief.json

python3 scripts/python_runtime.py scripts/apply_pptx_style_fragment.py \
  --workspace /absolute/path/decks/my-deck \
  --fragment /absolute/path/decks/my-deck/style_extract_design_brief.json \
  --report /absolute/path/decks/my-deck/style_fragment_apply_report.json
```

Pass `--recursive` when pointing `--input` at a directory of reference decks. Preview candidate styles against your outline with `present.py audition` before building the full deck. Use `--preserve-existing` on `apply_pptx_style_fragment.py` when a workspace already has intentional style decisions.

## Use `unpack_pptx.py` and `pack_pptx.py` For

Use raw XML edits only when higher-level tools cannot express the change:

- Custom XML tags, custom properties, or embedded JSON in a slide part.
- Swapping embedded media at the package level.
- Repairing broken relationships or content types.
- Scripted find-replace inside theme or master XML.
- Adapting a strict branded `.pptx` template where slide masters must remain byte-preserved.

```bash
python3 scripts/python_runtime.py scripts/unpack_pptx.py \
  --input deck.pptx --outdir /tmp/deck-unpacked \
  --pretty-print --escape-smart-quotes
# Edit XML files under /tmp/deck-unpacked/ (ppt/slides/slideN.xml, etc.)
python3 scripts/python_runtime.py scripts/clean_unpacked.py --input /tmp/deck-unpacked
python3 scripts/python_runtime.py scripts/pack_pptx.py \
  --indir /tmp/deck-unpacked --output deck_new.pptx --overwrite
```

Useful flags:

- `--pretty-print` reformats `.xml` and `.rels` parts with 2-space indentation and preserves standard OOXML prefixes (`p:`, `a:`, `r:`).
- `--escape-smart-quotes` converts curly quotes, dashes, and ellipses to XML numeric entities so text editors do not corrupt glyphs on save.

`pack_pptx.py` writes `[Content_Types].xml` first with DEFLATE compression as PowerPoint expects. Do not rezip with a plain shell `zip` command. Always run `clean_unpacked.py` before `pack_pptx.py` to remove orphaned slides, media, and stale `Content_Types.xml` overrides.

### Branded Template Adaptation Steps

When a strict corporate or institutional `.pptx` template must keep its exact slide masters:

1. **Inspect the template** with a thumbnail grid and text dump:
   ```bash
   python3 scripts/python_runtime.py scripts/thumbnail.py --input template.pptx --output template-grid.jpg
   python3 -m markitdown template.pptx > template-text.md
   ```
2. **Map each content section to varied template slides** (multi-column, image plus text, section dividers, stat callouts, tables) instead of repeating one bullet slide.
3. **Unpack** with `--pretty-print --escape-smart-quotes`.
4. **Apply structural edits first** (duplicate, delete, and reorder `<p:sldIdLst>` in `ppt/presentation.xml` via `scripts/add_slide.py`) before editing slide text.
5. **Edit `<a:t>` runs per slide**:
   - Bold titles and inline labels via `<a:rPr b="1">`.
   - Never insert literal unicode bullets (`•`); use layout-inherited bullets or `<a:buChar>` / `<a:buAutoNum>`.
   - Preserve `xml:space="preserve"` on runs with leading or trailing spaces.
   - Keep one `<a:p>` per item rather than concatenating items with `\n`.
   - Delete entire unused shape groups rather than emptying only their text.
6. **Clean orphans** with `clean_unpacked.py` and **pack** with `pack_pptx.py`.
7. **Run QA** with `present.py qa`.

### XML-Editing Notes

- Use `defusedxml.minidom` or `xml.etree.ElementTree` with registered OOXML namespace prefixes rather than `sed` or `awk`.
- Independent slide XML files can be edited in parallel safely.

## Mandatory QA After Any Edit

Text replacement frequently introduces overflow when a short phrase becomes longer. Always re-verify the edited deck:

```bash
python3 scripts/present.py qa \
  --pptx /absolute/path/deck_v2.pptx \
  --out-dir /absolute/path/pptx-qa-edit \
  --style-preset executive-clinical \
  --accessibility \
  --run-visual-review
```

Add `--skip-render` when LibreOffice is unavailable, then rerun with rendering and inspect the actual slide images before delivery. If overflow occurs, shorten the text, adjust layout allocation in source, or rebuild from an extracted outline.
