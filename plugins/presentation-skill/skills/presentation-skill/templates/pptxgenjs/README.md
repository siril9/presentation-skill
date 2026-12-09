# templates/pptxgenjs

Template modules for the default pptxgenjs renderer (`scripts/build_deck_pptxgenjs.js`). These modules are plain CommonJS, so `require()` from the builder pulls them in without a bundler.

The pptxgenjs renderer is the default path. `scripts/build_deck.py` remains the fallback only for legacy or python-pptx-specific chart behavior that the fast editable path does not cover.

Lab and report decks use `deck_style.header_variant` to vary the clean content header without changing the evidence-first layout. Supported values are `auto`, `left-accent`, `split-rule`, `title-rule`, `side-rail`, `top-bottom-rule`, and `plain`; the `lab-report` preset defaults to `auto`. Set `deck_style.style_seed` to a short stable deck-specific string when auto header variation should be reproducible but not identical across similar lab reports.

Workspace builds record the resulting per-slide `resolved_treatments` and `resolved_treatment_summary` in `build/outline_resolved.json`, and readiness Markdown summarizes the selected header-variant counts before render. When a slide uses `treatment_key`, build-time style-reference resolution also records `resolved_treatments.style_reference_layout` with the selected reference ID, treatment key, source and resolved variant, content-recipe library version, and content-recipe signature.

The same `header_mode: "lab-clean"` report chrome can be layered over other presets when a deck needs a boardroom, editorial, research, or journal palette while keeping restrained heading and accent-rule rhythm.

Deck-level structure is selected through one of eight composition grammars: Answer Pyramid, Evidence Plate, Care Pathway, Editorial Spread, Thesis Stage, Operating Grid, Public Docket, and Telemetry Canvas. Each grammar provides v2 role contracts for title, section, evidence, comparison, chart, table, decision, and references. Contracts contain normalized semantic slots and render through reusable primitives, so native text, charts, and tables stay editable. `role_layout_variant` may be `primary`, `alternate`, or `dense`. Keep the grammar coherent; do not splice unrelated page systems together. New workspaces use v2 automatically. A v1-only workspace remains on the legacy role system until the explicit idempotent upgrader is run.

Lower-level `page_system` values remain available for bounded rendering: `clinical-rail`, `board-ledger`, `editorial-field`, `command-canvas`, `lab-plate`, and `investor-thesis`. Each preset also owns a `structural_motif`. These 13 motif contracts change persistent page geometry inside a page system so related families do not differ only by palette. Keep the preset motif unless intentionally recomposing the whole structural contract.

- `image-sidebar` supports `analysis-rail`, `evidence-mosaic`, and `editorial-atlas` through `image_sidebar_mode`, measuring declared sidebar interpretation at readable sizes.
- `comparison-2col` supports `open-columns` and metric-led `scorecard` through `comparison_mode`.
- `chart` slides can use `deck_style.chart_treatment` or slide-level `chart_treatment` to choose `standard`, `facts-below`, `facts-right`, `minimal`, `hero-stat`, `threshold-band`, or `sparse-wide` compositions while keeping chart JSON and captions editable.
- `table` slides can use `deck_style.table_treatment` or slide-level `table_treatment` to choose `standard`, `compact-ledger`, `readout-sidecar`, `decision-matrix`, or `journal-grid` compositions.
- `flow` slides render native editable 2 to 4 stage ordered methods (`flow_steps`, with `flow_layout: auto | strip | bands`) preserving authored reading order, with optional Mermaid diagram image rendering when a Mermaid diagram is supplied.
- `footer_mode: source-line` reserves a compact provenance line for `sources`, `refs` or `references`, and the page number.

The builder validates enum-like `deck_style` and slide-level treatment values before writing a `.pptx`, so quick-deck calls fail on misspellings instead of silently falling back to defaults.

## Modules

| File | Responsibility |
| --- | --- |
| `presets.js` | Style presets (palette and font pair) keyed by canonical preset names. Exports `getPreset(name)` and `listPresets()`. |
| `slides.js` | Slide-family renderers, v2 role-contract recipes, and shared chrome. |
| `role_layout_contracts.js` | Loads and validates the eight-grammar role-layout catalog and resolves bounded per-slide variants. |
| `render_plan.js` | Builds the semantic render plan separating role, variant, and explicit fallback routing. |
| `readable_role_layouts.js` | High-readability slot measurement, table rebalancing, and evidence-preserving layout helpers. |
| `space_allocation.js` | Shared vertical and horizontal space reservation for headers, evidence regions, callouts, and footers. |

## Slide Family Map (16 Content Variants Plus Title and Section)

| Outline shape | Renderer | Notes |
| --- | --- | --- |
| `type: title` | `renderTitle` | Full-bleed or grammar-aligned cover; optional `background_image`. |
| `type: section` | `renderSection` | Grammar-aligned section divider slide. |
| `content / standard` | `renderStandard` | Bullets plus optional right-side highlights panel. |
| `content / cards-2` | `renderCards` | Two square-edged cards with flush top accent rail. |
| `content / cards-3` | `renderCards` | Three equal-width or promoted-lead cards. |
| `content / split` | `renderSplit` | Bullets left, dark highlights panel right. |
| `content / timeline` | `renderTimeline` | Milestone sequence with rail, staggered, bands, open-events, or chapter-spread treatment. |
| `content / stats` | `renderStats` | Oversized fact tiles (value, label, caption, and source). |
| `content / kpi-hero` | `renderKpiHero` | Single dark KPI emphasis slide. |
| `content / table` | `renderTable` | Native editable table with column rebalancing and grammar-aware interpretation regions. |
| `content / lab-run-results` | `renderLabRunResults` | Compact editable lab and result dashboard with semantic table cell fills. |
| `content / comparison-2col` | `renderComparison2col` | Measured two-column contrast with optional verdict band. |
| `content / matrix` | `renderMatrix` | 2x2 quadrant grid. |
| `content / flow` | `renderFlow` | Native editable 2 to 4 stage ordered methods (`flow_steps`, `auto`/`strip`/`bands`) or optional Mermaid diagram image. |
| `content / chart` | `renderChart` | Native editable bar, line, or pie chart from inline or staged chart JSON. |
| `content / image-sidebar` | `renderImageSidebar` | Dominant figure or image paired with a measured interpretation sidebar (`analysis-rail`, `evidence-mosaic`, `editorial-atlas`). |
| `content / scientific-figure` | `renderScientificFigure` | Editable multi-panel figure slide (`panel-grid`, `primary-rail`, `ledger-rail`, `strip-readout`) with `open`, `ruled`, or `panel` frames. |
| `content / generated-image` | `renderGeneratedImage` | Standalone labeled generated visual with prompt, model, and purpose metadata. |

Use the Python renderer (`scripts/build_deck.py`) only for legacy or python-pptx-specific chart payloads outside the fast editable path.

## Style Presets

The renderer exports 13 canonical presets: `arctic-minimal`, `bold-startup-narrative`, `charcoal-safety`, `data-heavy-boardroom`, `editorial-minimal`, `executive-clinical`, `forest-research`, `lab-report`, `lavender-ops`, `midnight-neon`, `paper-journal`, `sunset-investor`, and `warm-terracotta`. At most two presets share a composition grammar; the preset controls its bounded palette, typography, density, and treatment interpretation.

For scientific work that should read like print rather than a colored template, use `lab_monochrome_v1` with `lab-report` or `journal_monochrome_v1` with `paper-journal`. Both keep the page white and reserve their secondary accent for semantic emphasis so structure comes from the selected grammar.

Each preset returns `{ bg, bg_dark, surface, text, text_muted, accent_primary, accent_secondary, line, font_heading, font_body }`. `surface` and `line` are convenience tokens used by several slide families.

## House Rules

1. pptxgenjs hex colors never carry `#`. Write `"1493A4"`, never `"#1493A4"`.
2. Never reuse an options object across `addShape` or `addText` calls because pptxgenjs mutates options in place. Use the factory helpers (`textOpts()`, `shapeOpts()`, `cardShadow()`) so every call gets a fresh object.
3. Every text box sets `margin: 0` so baseline math matches layout coordinates exactly.
4. Canvas is `10.0" x 5.625"` (16:9) with `0.5"` side margins. Folded titles and subtitles are measured and return `contentTop`; body content must start from `contentTop`, not a fixed y-coordinate.
5. Keep background polarity coherent across a deck (for example, dark cover to light content body to dark section or closing slides) rather than bouncing randomly between light and dark mid-deck.
