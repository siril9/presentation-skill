# Discovery and Adoption

`presentation-skill` is an MIT-licensed PowerPoint skill for coding agents with local tool access. Build editable `.pptx` decks from `outline.json`, revise existing PowerPoints, or run layout and readability QA. The `0.15.0` development checkout and published `v0.14.0` release each include the CLI and a starter outline.

## Install

### Codex plugin

Add the repository's marketplace and install its published plugin:

```bash
codex plugin marketplace add siril9/presentation-skill --ref v0.14.0
codex plugin add presentation-skill@presentation-skill --json
```

You can also install **Presentation Skill** from the repository marketplace in `/plugins`. The CLI install reports `installedPath`. The skill root is `skills/presentation-skill` inside that path. To install from a local checkout, use `codex plugin marketplace add /absolute/path/to/presentation-skill` as the first command.

### Standalone agent skill

Install the published skill through [skills CLI](https://github.com/vercel-labs/skills) for Codex, Claude Code, Antigravity, or another supported coding agent:

```bash
npx skills add https://github.com/siril9/presentation-skill/tree/v0.14.0/plugins/presentation-skill/skills/presentation-skill \
  --skill presentation-skill
```

Follow the installer's agent and scope prompts, then use the skill directory printed by the installer. For a local development checkout, pass `/absolute/path/to/presentation-skill/plugins/presentation-skill/skills/presentation-skill` as the source. If your Codex installation includes `skill-installer`, you can ask it to install `siril9/presentation-skill` at ref `v0.14.0`, path `plugins/presentation-skill/skills/presentation-skill`.

### Direct CLI from a Git checkout

Clone for direct use without an agent. Use the checkout's root as the skill directory:

```bash
git clone --branch v0.14.0 https://github.com/siril9/presentation-skill.git
cd presentation-skill
```

### Runtime setup

Run these commands from the directory containing `SKILL.md`, `package-lock.json`, and `scripts/present.py`. They require Node.js 20.9+ and Python 3.12+. Rendered review uses LibreOffice and Poppler:

```bash
npm ci
npm run setup:python
npm run doctor
```

Setup installs pinned Python packages into `.venv`. The development CLI adds `python3 scripts/present.py doctor --require-render --json` to check build and render dependencies with machine-readable results. From your deck project, call `python3 /absolute/path/to/skill/scripts/present.py`.

## Try It

From your skill directory, build and verify the starter deck:

```bash
python3 scripts/present.py finalize \
  --outline examples/outline.json \
  --output /tmp/demo.pptx \
  --qa-dir /tmp/demo-qa
```

In Codex, type `$` and select `presentation-skill:presentation-skill` for the plugin or `presentation-skill` for a standalone install. In other supported agents, name it directly in a request:

```text
Use presentation-skill to build a 7-slide editable lab-report PowerPoint from
this CSV. Treat outline.json as source. Retain units, denominators, captions,
and limitations; choose layouts from the evidence, run QA, and inspect the
actual rendered slides before delivery.
```

Inspect the slide images in `/tmp/demo-qa/renders/` before delivery. In the `0.15.0` development CLI, use `python3 scripts/present.py catalog all` to discover presets, grammars, and variants, `python3 scripts/present.py validate --outline examples/outline.json` for static preflight, or add `--skip-render` to `finalize` for a static verification pass. See [SKILL.md](SKILL.md) for quick-deck, saved-workspace, data-scaffolding, and existing-deck routes.

## Release Evidence

Three eight-slide synthetic scientific studies provide 24 actual rendered slides: a white calibration decision, a dark signal contrast seminar, and a light sampling report, paired with earlier cross-domain studies covering lab, editorial, KPI, and operations decks.

- [Scientific showcase](https://github.com/siril9/presentation-skill/blob/main/examples/v0.14_lab_showcase.jpg), [cross-domain showcase](https://github.com/siril9/presentation-skill/blob/main/examples/v0.13_showcase.jpg), and [release manifest](https://github.com/siril9/presentation-skill/blob/main/examples/v0.14_lab_studies/release_manifest.json).
- Full contact sheets: [white calibration](https://github.com/siril9/presentation-skill/blob/main/examples/v0.14_lab_studies/white_calibration_contact_sheet.jpg), [dark contrast](https://github.com/siril9/presentation-skill/blob/main/examples/v0.14_lab_studies/dark_contrast_contact_sheet.jpg), and [light sampling report](https://github.com/siril9/presentation-skill/blob/main/examples/v0.14_lab_studies/light_river_report_contact_sheet.jpg).
- [v0.14.0 release](https://github.com/siril9/presentation-skill/releases/tag/v0.14.0) and [three decks plus reproducible source ZIP](https://github.com/siril9/presentation-skill/releases/download/v0.14.0/presentation-skill-v0.14-lab-studies.zip).
- Individual editable decks: [calibration](https://github.com/siril9/presentation-skill/releases/download/v0.14.0/white_calibration.pptx), [contrast](https://github.com/siril9/presentation-skill/releases/download/v0.14.0/dark_contrast.pptx), and [sampling](https://github.com/siril9/presentation-skill/releases/download/v0.14.0/light_river_report.pptx).

Only invented synthetic nonclinical data are used. These are design and editability studies, not empirical findings or cross-generator benchmarks. Earlier proof archive: [v0.13.1 release](https://github.com/siril9/presentation-skill/releases/tag/v0.13.1).

The [Slide Review extension](https://github.com/siril9/presentation-skill/tree/main/extensions/preview) is a separate local MCP pilot for side-by-side slide preview and revision-safe source edits. The repository marketplace is self-published. Agent and CLI use require local execution access.

## Agent and Directory Routing

Trigger requests include PowerPoint, PPTX, slide deck, presentation, deck redesign, existing-deck patching, scientific figures, CSV/Excel-to-slides, and layout/readability QA. Search terms: source-first PPTX compiler, editable PowerPoint skill, agent presentation skill, scientific slide deck, slide QA.

`SKILL.md` frontmatter supplies the skill name and trigger description. Additional search metadata lives in [agents/discovery.json](agents/discovery.json), and [agents/openai.yaml](agents/openai.yaml) provides the compact agent prompt. Skip pure text brainstorming when no deck artifact is needed.

## Share

Share the [repository](https://github.com/siril9/presentation-skill), [latest release](https://github.com/siril9/presentation-skill/releases/latest), or [skills.sh listing](https://www.skills.sh/siril9/presentation-skill/presentation-skill). Use pinned release links for version-specific commands and evidence. See the [promotion kit](https://github.com/siril9/presentation-skill/blob/main/docs/PROMOTION.md) and [plugin publication guide](https://github.com/siril9/presentation-skill/blob/main/docs/PLUGIN_PUBLICATION.md).
