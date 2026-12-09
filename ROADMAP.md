# presentation-skill Roadmap

This roadmap tracks what `presentation-skill` has already solved through `v0.14.0` and the concrete engineering tracks guiding `v0.15` through `v1.0`. Every track follows the same rule from `AGENTS.md`: fix shared causes in the compiler and verification loop rather than patching individual showcase decks, and ship changes only after automated checks and rendered proof pass.

## December priorities

1. **Find and run the skill.** Give people a verified local install and a short first request. Give agents a precise description and one route each for creating, editing, and reviewing slides. Check the packaged copy from outside its repository.
2. **Improve the first draft.** Route ordinary topics to a general design. Let the evidence determine whether a slide needs a chart, figure, table, ordered method, or just text. Evaluate the resulting PowerPoint on a fixed audience, decision, and source packet when model behavior changes.
3. **Protect the user's original exhibits.** Prioritize silent changes to chart data, text, and formatting when editing an existing deck. Keep unsupported conversions visible to the reviewer.
4. **Evaluate the next release with readers.** Pair a decision memo, a qualitative teaching deck, and a figure-led research update across multiple independent runs. Have readers identify the main conclusion, evidence, and limit before scoring appearance. Use recurrent failures to prioritize native layout and editability work below.

## North Star

Make coding agents build natively editable PowerPoint decks that stand up to real scientific, technical, and executive scrutiny: clear hierarchy, argument-driven structure, preserved evidence, reproducible source, and verified rendered output.

## What Is Already Shipped (`v0.1` to `v0.14`)

- **Source-first compiler and CLI (`scripts/present.py`)**: single front-door workflow covering runtime health checks, compact route briefs, style auditions, workspace initialization, builds, quick finalization, static preflight, QA, data scaffolding, and existing-deck inspection and patching.
- **Editable native pptxgenjs renderer**: 16 content variants plus title and section slides, native 2 to 4 stage ordered methods, four scientific-figure layouts with bounded frames, measured interpretation sidebars, and editable charts and tables.
- **Design systems above palettes**: 13 style families (including monochrome scientific and journal modes), 8 full-deck composition grammars with distinct reading paths, and an on-demand descriptor-only style corpus with zero copied proprietary assets.
- **Layered verification and provenance**: deterministic geometry, readability, contrast, placeholder, accessibility, and mapped visible source-retention checks; field-level `repair_packet.json`; verified render caching; and hash-bound visual-review receipts that prevent stale approval across rebuilds.
- **Foundations for next-generation editing and evaluation**: versioned coordinate-free Deck IR (`scripts/deck_ir.py`, `schemas/deck_ir.schema.json`), preserve-by-default reference deck inspection and guarded text, alt-text, and table-cell patching (`scripts/reference_deck.py`), an offline blinded cross-generator benchmark harness (`references/benchmark_protocol.md`), and a local Slide Review MCP extension (`extensions/preview/`) featuring all 13 presets in the audition selector, multi-slide comparison switching, bounded revision-safe edits across title, subtitle, bullets, footer, interpretation, and role-layout variants, and actionable structured build and QA diagnostics.

## Active Engineering Tracks (`v0.15` to `v1.0`)

### 1. Native PowerPoint Slide Masters and Named Placeholders

- **Problem**: Today, shared chrome, headers, footers, and typography are stamped onto each slide as individual shapes. Recipients editing the delivered `.pptx` in PowerPoint cannot adjust a master once and see clean inheritance across slides.
- **Deliverables**:
  - Compile shared deck styling, background systems, header rules, and footer zones into native OOXML slide masters and named placeholders in `templates/pptxgenjs/`.
  - Retain slide-local evidence objects (native tables, charts, methods, figures) while letting titles, subtitles, and page chrome inherit from the master.
  - Verify master/layout inheritance directly on emitted `.pptx` XML in automated tests.
- **Done Gate**: Master edits propagate cleanly in PowerPoint and LibreOffice without breaking geometry, contrast, or source-retention checks.

### 2. Deck IR as the Single Compiler Spine and Editability Auditing

- **Problem**: `deck_ir.json` is currently derived alongside workspace builds rather than driving the renderer directly, and source availability can be mistaken for native PowerPoint editability when fallbacks or font substitutions occur.
- **Deliverables**:
  - Make coordinate-free `deck_ir.json` the primary contract feeding layout compilation and multi-backend adapters.
  - Add an emitted-editability audit that compares actual objects in the built `.pptx` against declared IR intent, recording raster fallbacks, missing fonts, and non-editable shapes explicitly in QA reports.
- **Done Gate**: Every build reports an exact emitted-vs-declared editability diff with zero silent rasterization or silent fallback substitutions.

### 3. Interactive Slide Review MCP (From Local Pilot to Daily Workflow)

- **Problem**: The local Slide Review extension (`extensions/preview/`) proves click-slide -> source-edit -> fresh-QA rebuild works beside chat across all 13 presets, but setup still requires manual local path wiring in MCP hosts and inline edits do not yet cover table data, chart series, or figure bindings.
- **Deliverables**:
  - Expand `presentation_update_slide` to structured table-cell, chart-data, and figure-binding edits while keeping exact revision preconditions and full QA.
  - Add a frictionless host-agnostic local review command (so Claude Code, Antigravity, and terminal users without an MCP App side panel get the same slide-by-slide visual inspection workflow).
  - Document and harden the optional hosted HTTPS MCP path (authentication, per-user isolation, retention policy) as a separate deployment milestone without adding dependencies to the core local skill.
- **Done Gate**: Interactive edits across desktop and narrow viewports preserve source-first semantics, pass protocol and browser integration tests, and never bypass rendered QA.

### 4. Deeper Preserve-by-Default Editing on Existing Decks

- **Problem**: Real teams frequently hand agents an existing corporate or lab `.pptx` with no outline source. Guarded patching currently covers text, alt-text, and table-cell updates, while chart-series and media changes still drop down to raw XML unpacking.
- **Deliverables**:
  - Build semantic reference-deck catalogs capturing inferred slide roles, protected brand regions, master inheritance, and explicit keep/replace/delete media mappings.
  - Extend `scripts/reference_deck.py` beyond run-preserving text, alt-text, and table-cell patches to guarded native chart-series updates and media or asset swaps with strict non-regression proofs on untouched slides and shapes.
  - Improve `scripts/extract_pptx_style.py` to map extracted theme colors and typography across all 13 preset families.
- **Done Gate**: Patched real-world reference decks prove untouched geometry, formatting, and relationships stayed intact while passing full geometric and rendered QA.

### 5. First-Class Scientific Data, Figure, and Notebook Pipelines

- **Problem**: Researchers and analysts want a reliable path from raw CSV, Excel, or Python/Jupyter outputs to publication-grade slides without tiny manuscript-sized plot labels, cropped bar axes, or manually transcribed numbers that drift from the source table.
- **Deliverables**:
  - Expand `present.py scaffold-data` and quick-deck data ingestion to support multi-panel figures, scatter/residual/error-bar plots, and native summary tables directly from CSV, TSV, XLSX, and JSON inputs with slide-calibrated typography floors.
  - Add automated data-to-slide provenance checks that cross-check headline numbers, denominators, units, and zero-baseline bar charts against the staged dataset manifest before render.
- **Done Gate**: Re-running a data script regenerates figures, updates bound slide data deterministically, and fails preflight if key values or caveats drift out of sync.

### 6. Published Blinded Cross-Generator Benchmarks

- **Problem**: Most slide-generation comparisons are cherry-picked screenshots or unblinded self-evaluations. The repository already ships an honest protocol (`references/benchmark_protocol.md`), but published multi-arm results remain to be executed.
- **Deliverables**:
  - Run a frozen hidden prompt matrix across representative domains (scientific/lab, board/executive, operational, editorial) with three seeds per prompt and zero dropped failures.
  - Conduct blinded Content, Aesthetics, and Editability scoring comparing native agent generation, peer slide workflows, and `presentation-skill`, reporting full denominators, hard-gate failure rates, and paired bootstrap confidence intervals.
- **Done Gate**: Publish reproducible protocol artifacts, aggregate statistics, and failure analyses without omitting unsuccessful runs or overclaiming beyond supported intervals.

### 7. Lean Core and Cross-Agent Portability

- **Problem**: Rapid iteration grew `scripts/` to roughly 150 files mixing core runtime tools with maintainer smoke tests and one-off showcase builders, pushing package size near distribution budgets and obscuring the public surface.
- **Deliverables**:
  - Keep npm and plugin distributions strictly focused on runtime files with healthy byte-budget headroom, separating maintainer gallery and smoke tooling cleanly.
  - Keep `SKILL.md`, `present.py`, and discovery metadata clean, model-agnostic, and tested across Codex, Claude Code, Antigravity, and other `skills.sh` agents from any working directory.
  - Retire stale legacy references so every progressive reference matches the current CLI and design rules.
- **Done Gate**: `npm run doctor`, full test suites, and distribution parity checks pass cleanly across fresh checkouts regardless of directory depth.

## Release and Verification Gates

Before tagging and publishing any release:

1. `npm run doctor` passes with full Python, Node, and render-tool readiness verified.
2. `npm run check:python`, `npm run check:node`, `npm run check:present`, `npm run check:adaptive-runtime`, and `npm run check:focused` pass with zero failures.
3. Full Python `unittest` (`python3 scripts/python_runtime.py -m unittest discover -s tests`) and Node renderer tests pass.
4. `extensions/preview` passes `npm test` and `npm run build` whenever extension or core renderer interfaces change.
5. `python3 scripts/sync_plugin_snapshot.py` and `npm run check:distribution` pass within packed, unpacked, and plugin byte budgets.
6. Any visual, layout, or routing change includes paired rendered proof and exact hash-bound visual-review receipts (`scripts/visual_review_receipt.py`) per [`DEVELOPMENT.md`](DEVELOPMENT.md).
7. `git status` is clean of temporary workspaces, local telemetry logs, and personal paths.
