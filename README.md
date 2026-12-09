# presentation-skill

A source-first PowerPoint compiler and verification loop for coding agents. Author structured JSON, build natively editable `.pptx` slides, check layout and retained evidence, and inspect actual renders before delivery.

[![Release](https://img.shields.io/github/v/release/siril9/presentation-skill?sort=semver)](https://github.com/siril9/presentation-skill/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-111827.svg)](LICENSE)
[![Built with pptxgenjs](https://img.shields.io/badge/renderer-pptxgenjs-2563eb.svg)](templates/pptxgenjs/README.md)
[![skills.sh](https://skills.sh/b/siril9/presentation-skill)](https://www.skills.sh/siril9/presentation-skill/presentation-skill)

[Install](#install) · [Try the CLI](#build-and-verify-your-first-deck) · [Example slides](#example-slides) · [Agent instructions](SKILL.md)

![Scientific and report studies built with presentation-skill](examples/v0.14_lab_showcase.jpg)

*Six slides from three eight-slide synthetic scientific studies (calibration, signal contrast, and sampling): native editable charts, tables, ordered methods, dominant plots, and measured interpretation sidebars.*

## Quick Start

### Install

Choose one installation method. The published examples below use `v0.14.0`. This source checkout is the `0.15.0` development version.

**Codex plugin**

```bash
codex plugin marketplace add siril9/presentation-skill --ref v0.14.0
codex plugin add presentation-skill@presentation-skill --json
```

The install result includes `installedPath`. Open that directory and then `skills/presentation-skill`. You can also select **Presentation Skill** from the repository marketplace in `/plugins`. For a local checkout, replace the marketplace command with `codex plugin marketplace add /absolute/path/to/presentation-skill` using the repository root.

**Standalone skill for Codex, Claude Code, Antigravity, and other supported coding agents**

```bash
npx skills add https://github.com/siril9/presentation-skill/tree/v0.14.0/plugins/presentation-skill/skills/presentation-skill \
  --skill presentation-skill
```

Use the installed directory printed by `skills`. See the [discovery guide](DISCOVERY.md) for the Codex skill installer, local snapshot installs, and using a Git checkout directly.

### Set up the runtime

Open the directory containing the installed `SKILL.md`, `package-lock.json`, and `scripts/present.py`. For a direct Git checkout, use the repository root. With Node.js 20.9+ and Python 3.12+ available, run:

```bash
npm ci
npm run setup:python
npm run doctor
```

Setup creates `.venv` and installs the pinned Python packages. Rendered review also needs LibreOffice and Poppler on `PATH`. The development CLI adds `python3 scripts/present.py doctor --require-render --json` to verify all build and render tools with machine-readable results.

### Build and verify your first deck

From the directory you set up, build and verify the included example using a writable destination:

```bash
python3 scripts/present.py finalize \
  --outline examples/outline.json \
  --output /tmp/demo.pptx \
  --qa-dir /tmp/demo-qa
```

Inspect the images in `/tmp/demo-qa/renders/` before delivery. From another working directory, call `python3 /absolute/path/to/skill/scripts/present.py` and supply paths to your deck's inputs and outputs.

The `0.15.0` development CLI adds `catalog all` for presets, grammars, and slide variants, `validate --outline examples/outline.json` for static preflight, and `finalize --skip-render` for a static build and QA pass.

### Prompt your agent

In Codex, type `$` and select `presentation-skill:presentation-skill` for the plugin or `presentation-skill` for a standalone install. In other supported agents, name `presentation-skill` in the request.

> Use `presentation-skill` to build a 7-slide editable PowerPoint deck. Author `outline.json` as source, pick a preset and composition grammar that fit the argument, use native charts, tables, or figures where they carry the evidence, and run QA plus rendered slide review before delivery.

## Example slides

For a short decision briefing, open the [four-slide library pickup example](examples/library_pickup/README.md). It includes the editable source and a side-by-side discussion of how chart choice, emphasis, and spacing changed across revisions.

![Cross-domain slide showcase across lab, editorial, KPI, and operations decks](examples/v0.13_showcase.jpg)

*Cross-domain range from the same compiler: lab evidence tables, editorial sequencing, dark KPI framing, and operational decision registers.*

Full eight-slide contact sheets: [white calibration](examples/v0.14_lab_studies/white_calibration_contact_sheet.jpg), [dark contrast](examples/v0.14_lab_studies/dark_contrast_contact_sheet.jpg), and [light sampling report](examples/v0.14_lab_studies/light_river_report_contact_sheet.jpg). Download all [three editable decks and reproducible source](https://github.com/siril9/presentation-skill/releases/download/v0.14.0/presentation-skill-v0.14-lab-studies.zip), or individual [calibration](https://github.com/siril9/presentation-skill/releases/download/v0.14.0/white_calibration.pptx), [contrast](https://github.com/siril9/presentation-skill/releases/download/v0.14.0/dark_contrast.pptx), and [sampling](https://github.com/siril9/presentation-skill/releases/download/v0.14.0/light_river_report.pptx) files. The [release manifest](examples/v0.14_lab_studies/release_manifest.json) maps all 24 slides to their source files and review receipts. Earlier proof archive: [v0.13.1 release](https://github.com/siril9/presentation-skill/releases/tag/v0.13.1).

## Why I Built This

Most AI slide tools trap users in a false binary:

- **Web and HTML slide tools** look polished in a browser, then flatten into uneditable screenshots or lossy conversions the moment a collaborator asks for a PowerPoint file.
- **Ad-hoc AI `pptxgenjs` or `python-pptx` scripts** emit editable shapes, then break in practice: wrapped titles collide with body copy, text shrinks to stay inside boxes, caveats quietly disappear, and every slide repeats the same three-card grid.

`presentation-skill` bets on four architectural ideas instead:

1. **Decks are source code.** `outline.json`, planning contracts, local data files, and figure scripts are the source of truth. The `.pptx` is a compiled build artifact. When something needs repair, fix the source and rebuild rather than hand-patching generated XML.
2. **Clear division of labor.** The model owns the argument, evidence selection, and design judgment. Deterministic code owns layout geometry, native PowerPoint objects, and verification. The skill stays model-neutral and retrieval-on-demand so one capable model can run the full loop without heavyweight orchestration.
3. **Argument drives structure, not palette.** Recoloring one template does not make a lab report read differently from a board memo or an editorial story. Eight full-deck composition grammars sit above 13 style families to control reading paths, framing, and spatial roles. Restraint is a first-class design mode: clean white scientific pages, crisp tables, and whitespace often beat decorative icons and card walls.
4. **Verify both pixels and meaning.** A slide can pass every geometric overlap check while silently dropping a table caveat, unit, or chart value. Layered verification checks layout geometry, mapped source retention into native PowerPoint objects, and actual rendered slide images, binding approvals to exact PPTX and render hashes so a rebuild never reuses stale sign-off.

## What You Can Do Today

The following examples use the `0.15.0` development CLI.

### One-Off Decks From a Prompt

Generate a compact route brief, author `outline.json`, and run the full build-and-verify pipeline:

```bash
python3 scripts/present.py brief \
  --topic "Q3 retention review" \
  --prompt "Board decision with a variance chart and owner table" \
  --pretty \
  --output quick_deck_agent_brief.json

python3 scripts/present.py finalize \
  --outline /absolute/path/outline.json \
  --output /absolute/path/out.pptx \
  --qa-dir /absolute/path/pptx-qa
```

When checks catch a problem, `repair_packet.json` points directly to the affected slide, source field, measured warning, and rendered image. Verified render caching accelerates rebuilds without ever caching visual approval. When design direction is genuinely uncertain, preview 2 to 3 candidate styles on identical content before committing:

```bash
python3 scripts/present.py audition \
  --outline /absolute/path/outline.json \
  --outdir /absolute/path/audition \
  --presets lab-report editorial-minimal warm-terracotta
```

### Scientific, Lab, and Data Reports

Turn local CSV, TSV, Excel, or JSON datasets into reproducible figure scripts and bound slide artifacts:

```bash
python3 scripts/present.py scaffold-data \
  --workspace /absolute/path/decks/my-study \
  --run \
  --bind-outline
```

The renderer ships with dedicated evidence structures: four scientific-figure layouts with `open`, `ruled`, or `panel` frames, measured interpretation sidebars that preserve readable type instead of shrinking prose, native editable 2 to 4 stage ordered methods (with Mermaid optional), semantic status tables (`lab-run-results`), and monochrome print-style options for lab and journal talks.

### Reusable Workspaces for Living Decks

For decks that will evolve across meetings or audits, initialize a workspace and separate fast drafts from full verified builds:

```bash
python3 scripts/present.py init \
  --workspace /absolute/path/decks/my-deck \
  --title "My Deck Title" \
  --prompt "Original request" \
  --style-preset auto

python3 scripts/present.py build --workspace /absolute/path/decks/my-deck --draft
python3 scripts/present.py build --workspace /absolute/path/decks/my-deck
```

`init` also accepts `--reference-pptx` and `--source-outline` to seed a workspace from existing material, and `build` supports `--data-path` and `--scaffold-data-artifacts` for reproducible data updates. Full workspace reference: [`references/deck_workspace_mode.md`](references/deck_workspace_mode.md).

### Preserve-by-Default Editing on Existing PowerPoint Files

When you receive a standalone `.pptx` without outline source, inspect its stable slide and shape IDs first and choose the least invasive tool:

```bash
python3 scripts/present.py inspect --input deck.pptx --output manifest.json
python3 scripts/present.py patch --input deck.pptx --patch patch.json --output deck_v2.pptx --report report.json
python3 scripts/present.py extract-outline --input deck.pptx --format outline --output outline.json
python3 scripts/present.py extract-style --input deck.pptx --output style_report.json
```

Guarded patches cover text, alt-text, and table-cell updates with preconditions, proving that untouched object identity, geometry, styling, and text remained intact. `extract-outline --format outline` emits a preflight-valid `outline.json` when you want to migrate an older deck into source-first workflows. Details in [`references/editing.md`](references/editing.md).

### Interactive Slide Review Beside Chat (Local MCP Pilot)

An optional local MCP extension in [`extensions/preview/`](extensions/preview/README.md) opens a **Slide Review** panel beside your coding-agent chat. Select any slide to inspect its current render and QA findings, audition across all 13 presets on identical content, and request bounded source edits guarded by exact revision checks. Rebuilds run through the same renderer and QA loop and automatically invalidate stale previews. Core CLI and skill usage requires none of the extension dependencies.

## How It Is Built

- **Editable pptxgenjs compiler**: 16 content variants (`standard`, `split`, `cards-2`, `cards-3`, `timeline`, `stats`, `kpi-hero`, `comparison-2col`, `matrix`, `chart`, `table`, `lab-run-results`, `image-sidebar`, `scientific-figure`, `flow`, and `generated-image`) plus title and section slides. Native text, ordered methods, charts, and tables remain editable in PowerPoint.
- **Design system above palettes**: 13 style families (`lab-report`, `executive-clinical`, `data-heavy-boardroom`, `bold-startup-narrative`, `sunset-investor`, `forest-research`, `midnight-neon`, `paper-journal`, `arctic-minimal`, `charcoal-safety`, `lavender-ops`, `warm-terracotta`, and `editorial-minimal`) paired with 8 composition grammars (`Answer Pyramid`, `Evidence Plate`, `Care Pathway`, `Editorial Spread`, `Thesis Stage`, `Operating Grid`, `Public Docket`, and `Telemetry Canvas`).
- **On-demand style memory**: A descriptor-only corpus of roughly 2,200 public deck-like records (no copied slide assets or templates) and a small original visual reference set provide bounded design signals without bloating model prompts.
- **Coordinate-free Deck IR**: Every workspace build emits a versioned `deck_ir.json` capturing stable semantic object IDs, reading order, evidence links, and editability metadata while leaving pixel placement to the renderer.
- **Layered verification**: Static preflight (`present.py validate`), geometry and whitespace checks, mapped visible source-retention checks on native text/tables/charts, accessibility checks, and rendered slide inspection (`present.py qa --pptx out.pptx --out-dir /tmp/qa`, or add `--skip-render` without LibreOffice). Hash-bound review receipts (`scripts/visual_review_receipt.py`) prevent stale approval across rebuilds.
- **Honest cross-generator benchmark protocol**: An offline, same-denominator evaluation harness in [`references/benchmark_protocol.md`](references/benchmark_protocol.md) with frozen hidden prompt manifests, three seeds per prompt, blinded Content/Aesthetics/Editability scoring, zero dropped failures, and paired bootstrap confidence intervals.

### Project Layout

```text
presentation-skill/
├── SKILL.md                  # agent workflow contract
├── DESIGN.md                 # typography, layout, and design DNA rules
├── ROADMAP.md                # shipped baseline and forward engineering tracks
├── DISCOVERY.md              # cross-agent discovery and install guide
├── agents/                   # agent prompt and machine discovery metadata
├── scripts/                  # present.py CLI, builders, QA, Deck IR, reference patching
├── templates/pptxgenjs/      # 16 editable slide variants, 13 presets, 8 grammars
├── schemas/                  # JSON schemas (including Deck IR)
├── references/               # progressive-load schemas, style corpus, benchmark protocol
├── examples/                 # quickstart outline and v0.14 reproducible lab studies
├── extensions/preview/       # optional local Slide Review MCP extension
├── plugins/                  # synced Codex plugin marketplace snapshot
├── docs/                     # release notes, prior-art research, publication guide
└── tests/                    # Python unittest and Node renderer test suites
```

## Where I Want to Push This Next

The full engineering roadmap lives in [`ROADMAP.md`](ROADMAP.md). The seven concrete directions I am pushing next grow directly out of the foundations already in this repository:

1. **Native PowerPoint Slide Masters and Named Placeholders**: Compile shared styling and framing into real OOXML masters and layouts so humans editing delivered decks in PowerPoint inherit clean slide masters instead of loose positioned shapes.
2. **Deck IR as the Single Compiler Spine**: Promote coordinate-free `deck_ir.json` from build artifact to primary compiler input, and audit actual emitted `.pptx` editability against declared IR intent so every raster fallback and font substitution is recorded explicitly.
3. **Interactive Slide Review as a Daily Workflow**: Grow [`extensions/preview/`](extensions/preview/README.md) from a local pilot into a richer source-first review studio supporting inline table, chart, and figure edits, smoother host-agnostic setup across coding agents, and an optional standalone local review mode.
4. **Deeper Preserve-by-Default Editing for Existing Decks**: Build semantic reference-deck catalogs (slide roles, protected regions, master inheritance) and expand guarded patching beyond text, alt-text, and table cells to native chart series and media swaps with non-regression proofs.
5. **First-Class Scientific Data and Notebook Pipelines**: Streamline CSV, Excel, and Python/Jupyter workflows into slide-sized figures and native tables with automated provenance checks for units, denominators, zero-baseline bars, and print-grade legibility.
6. **Published Blinded Cross-Generator Benchmarks**: Run and publish transparent same-denominator comparisons using [`references/benchmark_protocol.md`](references/benchmark_protocol.md) with full denominators and zero dropped failures.
7. **Lean Core and Cross-Agent Portability**: Separate public runtime scripts cleanly from maintainer showcase tools and verify consistent behavior across Codex, Claude Code, Antigravity, and other `skills.sh` agents.

## Scope and Boundaries

- **Local execution environment**: Building decks requires local Node.js and Python. Render-based visual verification uses LibreOffice (`soffice`) and Poppler (`pdftoppm`) when available; static builds and `--skip-render` checks run without them. Ordinary web chat without local tool execution cannot run this workflow directly.
- **Synthetic release studies**: All public examples use invented, synthetic, nonclinical data with reproducible generation scripts. They demonstrate composition, editability, and QA behavior rather than empirical research findings or cross-generator benchmark superiority.
- **Verification boundaries**: Mapped source-retention checks verify that declared captions, caveats, units, table cells, and chart values survive into native PowerPoint objects. They do not verify real-world factual truth, and automated geometry checks never substitute for inspecting the rendered slides.
- **Local distribution pilots**: The repository Codex plugin marketplace and the Slide Review MCP extension are self-published local pilots, not globally hosted services or officially curated store listings.

## Feedback

The most helpful issue reports include a concrete deck-quality miss: repeated layouts, crowded text, weak chart/table/figure choices, unreadable type, awkward whitespace, or a style mismatch. Open an issue with the [deck quality feedback template](.github/ISSUE_TEMPLATE/deck_quality_feedback.yml) and attach the prompt, preset, rendered image, or `outline.json` when possible.

## Releases

- [`v0.14.0`](docs/releases/v0.14.0.md): native ordered methods, readable scientific figures and measured sidebars, measured comparison fits, honest evidence fallbacks, local Slide Review MCP pilot, and three eight-slide synthetic studies.
- [`v0.13.1`](docs/releases/v0.13.1.md): cleaner inline slide showcase, deterministic skills-only plugin export, and dark KPI footer contrast repair.
- [`v0.13.0`](docs/releases/v0.13.0.md): content-preserving builds, mapped source-retention checks, aligned action panels, optional original visual references, and automatic verified render reuse.
- [`v0.12.0`](docs/releases/v0.12.0.md): readable slide variety, optional intake and style auditions, field-level repair packets, and verified render caching.
- [`v0.11.0`](https://github.com/siril9/presentation-skill/releases/tag/v0.11.0): monochrome scientific and journal deck systems, semantic subtitle sizing, non-inventive table readouts, and plugin parity checks.
- [`v0.10.0`](https://github.com/siril9/presentation-skill/releases/tag/v0.10.0): single public `present.py` CLI, compact default workspaces, model-adaptive workflow profiles, and lean npm/plugin packaging.
- [`v0.9.0`](https://github.com/siril9/presentation-skill/releases/tag/v0.9.0): eight full-deck composition grammars, coordinate-free Deck IR, preserve-by-default reference patching, blinded benchmark protocol, and 64-slide editable gallery.
- [`v0.8.0`](https://github.com/siril9/presentation-skill/releases/tag/v0.8.0): Codex plugin packaging, repository marketplace manifest, and synced plugin snapshot.
- [`v0.7.0`](https://github.com/siril9/presentation-skill/releases/tag/v0.7.0): composable token-atlas style routing in the default workflow and proof comparison boards.
- [`v0.6.0`](https://github.com/siril9/presentation-skill/releases/tag/v0.6.0): topic-aware style atom routing, reproducible composition prompts, and readable stats rendering.
- [`v0.5.0`](https://github.com/siril9/presentation-skill/releases/tag/v0.5.0): descriptor-only style corpus (roughly 2,200 records) and random-topic comparison gallery.
- [`v0.3.0`](https://github.com/siril9/presentation-skill/releases/tag/v0.3.0): large public descriptor style corpus ingestion.
- [`v0.2.0`](https://github.com/siril9/presentation-skill/releases/tag/v0.2.0): per-preset contact sheets and style-reference routing.
- [`v0.1.6`](https://github.com/siril9/presentation-skill/releases/tag/v0.1.6): initial tagged release with pptxgenjs variant renderer, workspace mode, and QA gate.

## Further Reading

- [`SKILL.md`](SKILL.md): canonical agent workflow contract and verification loop
- [`DESIGN.md`](DESIGN.md): design philosophy, typography floors, and layout rules
- [`ROADMAP.md`](ROADMAP.md): shipped capabilities and engineering direction
- [`DISCOVERY.md`](DISCOVERY.md): cross-agent install guide, trigger cues, and release proof links
- [`DEVELOPMENT.md`](DEVELOPMENT.md): maintainer paired-comparison and audit workflow
- [`extensions/preview/README.md`](extensions/preview/README.md): local Slide Review MCP extension guide

## License

MIT. See [`LICENSE`](LICENSE). Third-party dependencies retain their own licenses; no proprietary slide assets or templates are bundled.
