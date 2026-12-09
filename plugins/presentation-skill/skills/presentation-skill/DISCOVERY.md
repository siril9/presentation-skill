# Discovery and Adoption

`presentation-skill` 0.14.0 is an MIT-licensed, source-first PowerPoint compiler and QA loop for coding agents with local tool access. Author `outline.json`, build natively editable `.pptx` slides, verify layout and retained source content, and inspect actual rendered slides before delivery.

## Why Use It

- **Source-first and rebuildable**: `outline.json`, local datasets, and figure scripts remain authoritative. Fix source and rebuild instead of hand-patching compiled `.pptx` binaries.
- **Native editability where supported**: PowerPoint text, 2 to 4 stage ordered methods, charts, and tables stay editable. Scientific figures support `panel-grid`, `primary-rail`, `ledger-rail`, and `strip-readout` layouts with `open`, `ruled`, or `panel` frames, plus measured interpretation sidebars at readable type. Imported raster images and plotted figures remain distinct from editable native objects.
- **Argument-driven structure**: 13 style families and 8 full-deck composition grammars serve scientific, lab, clinical, board, investor, editorial, policy, and operational decks without forcing a fixed slide sequence or decorative chrome.
- **Layered verification**: Static preflight, geometry, readability, contrast, accessibility, and mapped visible source-retention checks (covering captions, caveats, units, table cells, and native chart values) run alongside actual rendered review and optional hash-bound review receipts. Source retention is not factual verification.
- **Lean, model-neutral workflow**: One capable coding agent can run compact briefs, optional intake questions, style auditions, focused repair packets, verified render caching, and preserve-by-default editing on existing `.pptx` files through `scripts/present.py` with no mandatory multi-agent ceremony.

## Install

Install through the [skills CLI](https://github.com/vercel-labs/skills) for Codex, Claude Code, Antigravity, and other supported coding agents:

```bash
npx skills add https://github.com/siril9/presentation-skill \
  --skill presentation-skill
```

For the pinned Codex plugin marketplace release:

```bash
codex plugin marketplace add siril9/presentation-skill --ref v0.14.0
```

Then open `/plugins` in Codex and install `presentation-skill` from **Presentation Skill**. Follow the [README setup instructions](https://github.com/siril9/presentation-skill#quick-start-60-seconds) to install local Node and Python dependencies and verify readiness with `python3 scripts/present.py doctor`.

Installer support does not mean every agent host has been tested end to end, and this repository marketplace is self-published rather than an official curated store listing. Ordinary chat without local execution tools cannot run this workflow directly.

## Try It

Inspect available presets, grammars, and variants, then validate and build the starter deck:

```bash
python3 scripts/present.py catalog all
python3 scripts/present.py validate --outline examples/outline.json
python3 scripts/present.py finalize \
  --outline examples/outline.json \
  --output /tmp/demo.pptx \
  --qa-dir /tmp/demo-qa
```

Or prompt an agent directly:

```text
Use presentation-skill to build a 7-slide editable lab-report PowerPoint from
this CSV. Treat outline.json as source. Retain units, denominators, captions,
and limitations; choose layouts from the evidence, run QA, and inspect the
actual rendered slides before delivery.
```

Read [SKILL.md](SKILL.md) for quick-deck, saved-workspace, data-scaffolding, and existing-deck routes. Generation does not require LibreOffice (`--skip-render` runs static verification); full rendered verification uses LibreOffice and Poppler when installed. A deferred render is never final visual approval.

## Release Evidence

Three eight-slide synthetic scientific studies provide 24 actual rendered slides: a white calibration decision, a dark signal contrast seminar, and a light sampling report, paired with earlier cross-domain studies covering lab, editorial, KPI, and operations decks.

- [Scientific showcase](https://github.com/siril9/presentation-skill/blob/main/examples/v0.14_lab_showcase.jpg), [cross-domain showcase](https://github.com/siril9/presentation-skill/blob/main/examples/v0.13_showcase.jpg), and [release manifest](https://github.com/siril9/presentation-skill/blob/main/examples/v0.14_lab_studies/release_manifest.json).
- Full contact sheets: [white calibration](https://github.com/siril9/presentation-skill/blob/main/examples/v0.14_lab_studies/white_calibration_contact_sheet.jpg), [dark contrast](https://github.com/siril9/presentation-skill/blob/main/examples/v0.14_lab_studies/dark_contrast_contact_sheet.jpg), and [light sampling report](https://github.com/siril9/presentation-skill/blob/main/examples/v0.14_lab_studies/light_river_report_contact_sheet.jpg).
- [v0.14.0 release](https://github.com/siril9/presentation-skill/releases/tag/v0.14.0) and [three decks plus reproducible source ZIP](https://github.com/siril9/presentation-skill/releases/download/v0.14.0/presentation-skill-v0.14-lab-studies.zip).
- Individual editable decks: [calibration](https://github.com/siril9/presentation-skill/releases/download/v0.14.0/white_calibration.pptx), [contrast](https://github.com/siril9/presentation-skill/releases/download/v0.14.0/dark_contrast.pptx), and [sampling](https://github.com/siril9/presentation-skill/releases/download/v0.14.0/light_river_report.pptx).

Only invented synthetic nonclinical data are used. These are design and editability studies, not empirical findings or cross-generator benchmarks. Earlier proof archive: [v0.13.1 release](https://github.com/siril9/presentation-skill/releases/tag/v0.13.1).

The optional [Slide Review extension](extensions/preview/README.md) is a local MCP pilot for side-by-side slide preview and revision-safe source edits. Core use does not require it, and no globally hosted service or curated listing is claimed.

## Agent and Directory Routing

Trigger requests include PowerPoint, PPTX, slide deck, presentation, deck redesign, existing-deck patching, scientific figures, CSV/Excel-to-slides, and layout/readability QA. Search terms: source-first PPTX compiler, editable PowerPoint skill, agent presentation skill, scientific slide deck, slide QA.

`SKILL.md` frontmatter supplies the skill name and trigger description. Additional search metadata lives in [agents/discovery.json](agents/discovery.json), and [agents/openai.yaml](agents/openai.yaml) provides the compact agent prompt. Skip pure text brainstorming when no deck artifact is needed.

## Share

General links: [repository](https://github.com/siril9/presentation-skill), [latest release](https://github.com/siril9/presentation-skill/releases/latest), [skills.sh listing](https://www.skills.sh/siril9/presentation-skill/presentation-skill), and [ROADMAP.md](ROADMAP.md). Use pinned release links for version-specific commands and evidence. Ready-to-adapt sharing copy lives in [docs/PROMOTION.md](https://github.com/siril9/presentation-skill/blob/main/docs/PROMOTION.md). For the official public plugin submission route, see [docs/PLUGIN_PUBLICATION.md](https://github.com/siril9/presentation-skill/blob/main/docs/PLUGIN_PUBLICATION.md); submission does not imply acceptance or curation.
