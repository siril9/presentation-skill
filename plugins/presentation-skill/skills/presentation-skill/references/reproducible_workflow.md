# Reproducible Data and Figure Workflow

Use this reference when a deck includes local tabular data (CSV, TSV, Excel, JSON, JSONL, Parquet, or Feather) or generated figures. Keep raw data, figure scripts, chart/table JSON, and `outline.json` as the single source of truth so every slide can be rebuilt deterministically.

## Runtime Policy

- Install runtime dependencies once per checkout (`npm install`, `npm run setup:python`, and `python3 scripts/present.py doctor`).
- Deck compilation uses Node.js (`pptxgenjs`) and the pinned Python virtual environment (`.venv`).
- LibreOffice (`soffice` or `unoserver`) and Poppler (`pdftoppm`) are required for rendered visual review. Use `--skip-render` (or `present.py build --draft`) for fast static iteration when rendering is deferred.

## End-to-End Data-to-Deck Pipeline

### 1. Create a Rebuildable Workspace

```bash
python3 scripts/present.py init \
  --workspace /absolute/path/decks/my-study \
  --title "Study Results Review" \
  --prompt "Evidence-led scientific review with charts, summary tables, and limitations" \
  --style-preset lab-report
```

Place raw local datasets under `data/` or `assets/data/`, or pass explicit paths with `--data-path`.

### 2. Scaffold Reproducible Figures, Charts, and Tables

```bash
python3 scripts/present.py scaffold-data \
  --workspace /absolute/path/decks/my-study \
  --data-path /absolute/path/study_results.csv \
  --run \
  --bind-outline
```

You can also invoke the underlying script directly with `python3 scripts/python_runtime.py scripts/scaffold_figure_artifacts.py`.

Scaffolding is intentionally conservative and transparent. For each tabular file (and each worksheet in an Excel workbook), it generates:

- `assets/make_figures.py`: deterministic matplotlib script that you can customize for grouping, error bars, statistical annotations, axis labels, and custom chart types.
- `assets/figures/<id>.png`: tightly cropped slide-ready figure with recorded dimensions, DPI, and exterior whitespace metrics.
- `assets/charts/<id>.json`: editable native PowerPoint chart payload.
- `assets/tables/<id>_summary.json`: compact native summary-table payload.
- `assets/artifacts_manifest.json`: SHA-256 source fingerprints, export settings, and rebuild provenance.
- `assets/analysis_summary.json` and `assets/analysis_summary.md`: numeric range, trend, and readability warnings.
- Updates to `design_brief.json` and `asset_plan.json` (plus slide binding updates in `outline.json` when `--bind-outline` is set).

If you prefer automatic scaffolding and binding during a workspace build:

```bash
python3 scripts/present.py build \
  --workspace /absolute/path/decks/my-study \
  --scaffold-data-artifacts \
  --data-path /absolute/path/study_results.csv \
  --auto-bind-artifacts \
  --draft
```

## Choosing the Right Visual Representation

Choose the slide structure from the evidence shape:

- **Native editable chart (`chart`)**: preferred for simple bar, line, and pie comparisons so recipients can edit data values directly in PowerPoint.
- **Native editable table (`table` or `lab-run-results`)**: preferred for exact counts, concordance matrices, QC status readouts, and multi-criteria decisions.
- **Generated scientific figure (`scientific-figure` or `image-sidebar`)**: preferred for multi-panel plots, distributions, residual plots, heatmaps, microscopy panels, or statistical overlays that native PowerPoint charts cannot express cleanly.
- **Native ordered method (`flow` with `flow_steps`)**: preferred for 2 to 4 stage pipelines so method labels and details remain editable PowerPoint shapes.

## Figure and Readability Standards

- Solve label sizing, aspect ratio, margins, and whitespace inside `assets/make_figures.py` before placing the figure on a slide.
- Target slide typography floors: titles at least 28 pt, body text at least 16 pt, supporting subtitles at least 13 pt, and captions, footers, and metadata at least 9 pt.
- Size matplotlib axis ticks, legends, and annotations so text remains legible at the inserted slide dimensions (target at least 13 pt equivalent at inserted size for primary plot labels).
- Include zero on bar chart axes by default. Set explicit non-zero bounds only for an intentional, clearly disclosed comparison.
- Retain units, denominators (`n`), captions, caveats, and stable source identifiers (`S1`, `S2`, etc.) on the slide where claims appear.
- Stage sourced external imagery through `asset_plan.json` with attribution. Keep generated imagery optional and accompanied by prompt, model, and purpose metadata.

## Validation, Build, and Verification Loop

1. **Static outline preflight (under 1 second)**:

```bash
python3 scripts/present.py validate \
  --outline /absolute/path/decks/my-study/outline.json \
  --strict
```

Exit codes: `0` clean, `1` warnings only, `2` blocking errors, `3` malformed JSON.

2. **Fast render-free build and static QA**:

```bash
python3 scripts/present.py build \
  --workspace /absolute/path/decks/my-study \
  --draft
```

3. **Full build with rendering, accessibility, and visual review**:

```bash
python3 scripts/present.py build \
  --workspace /absolute/path/decks/my-study
```

For standalone quick decks outside a workspace:

```bash
python3 scripts/present.py finalize \
  --outline /absolute/path/outline.json \
  --output /absolute/path/output.pptx \
  --qa-dir /absolute/path/qa
```

Add `--skip-render` to `present.py finalize` or `present.py build` for fast static iteration without LibreOffice. Remove `--skip-render` for final rendered verification.

4. **Source repair and hash-bound visual review**:

- When checks fail, read `repair_packet.json` (quick decks) or `build/qa/qa_report.json` (workspaces), fix `assets/make_figures.py` or `outline.json`, and rebuild. Never patch a generated `.pptx` in place when source exists.
- Inspect actual rendered slide images (`contact_sheet.jpg` and individual `slide-*.jpg` renders). Automated layout and source-retention checks do not prove factual accuracy or visual polish.
- For audited or public delivery, bind the actual human or model visual judgment to the exact `.pptx` and render hashes with `scripts/visual_review_receipt.py`:

```bash
python3 scripts/python_runtime.py scripts/visual_review_receipt.py create \
  --input /absolute/path/output.pptx \
  --renders-dir /absolute/path/qa/renders \
  --review /absolute/path/visual_judgment.json \
  --output /absolute/path/qa/visual_review_receipt.json
```

## Delivery Checklist

Before declaring a data-backed deck ready:

- Source data fingerprints, `assets/make_figures.py`, `assets/artifacts_manifest.json`, and `outline.json` are current and reproducible.
- All automated geometry, placeholder, accessibility, and mapped source-retention checks pass.
- Rendered slides have been visually inspected for clipping, overlaps, contrast, whitespace balance, and readable plot labels.
- Critical numbers, units, denominators, caveats, and source citations match the underlying data.
