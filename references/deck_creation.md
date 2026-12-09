# Creating Decks From Scratch

Use `scripts/present.py` as the front-door workflow for creating new source-first decks. Author `outline.json` from the evidence and argument, compile editable PowerPoint objects deterministically, and fix any QA findings in source before rebuilding.

## Step-by-Step Quick Deck Workflow (5 to 10 Slides)

1. **Check the local runtime once**:

```bash
python3 scripts/present.py doctor
```

2. **Inspect available presets, grammars, and variants when needed**:

```bash
python3 scripts/present.py catalog
```

3. **Generate a compact routing brief**:

```bash
python3 scripts/present.py brief \
  --topic "Deck topic" \
  --prompt "Original user request" \
  --slides 7 \
  --profile auto \
  --output /absolute/path/quick_deck_agent_brief.json
```

4. **Author `outline.json`**:
   - Copy the selected `route_candidates` entry's `style_preset` and use its `grammar_id` as `deck_style.composition_grammar`. Copy `readability_contract` from `outline_contract.deck_style`.
   - Give each slide a specific takeaway. Choose its `role` and `variant` from the material that supports it, such as a chart for a pattern, a table for exact values, or concise text for synthesis. Use starter layouts only when the available evidence supports them.
   - Consult `references/outline_schema.md` only for unfamiliar variant fields.

5. **Run fast static preflight (under 1 second)**:

```bash
python3 scripts/present.py validate \
  --outline /absolute/path/outline.json \
  --strict
```

6. **Build, render, and verify**:

```bash
python3 scripts/present.py finalize \
  --outline /absolute/path/outline.json \
  --output /absolute/path/output.pptx \
  --qa-dir /absolute/path/qa
```

Pass `--skip-render` during fast static iteration when LibreOffice is absent or deferred, then rerun without `--skip-render` and inspect the rendered slide images (`contact_sheet.jpg` and `slide-*.jpg`) before delivery.

7. **Repair in source and rebuild**:
   - If checks fail, inspect `repair_packet.json` and the affected slide renders.
   - Edit `outline.json` (or data/figure scripts) and rerun `present.py finalize` until automated checks and rendered visual review pass.
   - Do not patch a generated `.pptx` in place when `outline.json` exists.

## Reusable Workspace Workflow

When a deck will be extended, audited, or paired with local CSV/Excel data scripts, use a persistent workspace:

```bash
python3 scripts/present.py init \
  --workspace /absolute/path/decks/my-deck \
  --title "My Deck Title" \
  --prompt "Original user request" \
  --profile auto

python3 scripts/present.py build \
  --workspace /absolute/path/decks/my-deck \
  --draft

python3 scripts/present.py build \
  --workspace /absolute/path/decks/my-deck
```

See `references/deck_workspace_mode.md` for full workspace planning files and `references/reproducible_workflow.md` for data-to-figure scaffolding.
