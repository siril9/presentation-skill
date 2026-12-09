---
name: presentation-skill
description: Create or redesign editable PowerPoint slide decks (.pptx) from notes, data, or an existing presentation. Also use for targeted slide edits and rendered layout reviews.
---

# Presentation Skill

Deliver the requested PowerPoint and its editable source. For an outline-only or review-only request, stop at the requested deliverable. Use the CLI in this skill directory. From another directory, invoke the script by its absolute path and keep deck files in the user's project.

## Choose the starting point

| What the user brings | Start here |
| --- | --- |
| Notes, a brief, or data for a new deck | Use the quick workflow below. For ongoing work with changing data or assets, use a [saved workspace](references/deck_workspace_mode.md). |
| An outline or a workspace created by this skill | Edit its source and rebuild. For a selected slide in a connected Slide Review session, use the [preview extension](references/preview_extension.md) to identify the slide and current revision. |
| Only a PowerPoint file | Run `python3 scripts/present.py inspect --input input.pptx --output manifest.json`. For a small wording or table-cell change, patch a copy. For a redesign, inspect the original exhibits and reconcile extracted content against them. [Existing deck editing](references/editing.md) |
| A deck to review | Run `python3 scripts/present.py qa --pptx input.pptx --out-dir qa`, then inspect the slides. Return slide-specific findings and respect the requested edit scope. |

Check a new installation with `python3 scripts/present.py doctor --require-render`. For missing Python packages, use `python3 scripts/present.py doctor --bootstrap`. Install missing Node dependencies in the skill directory with `npm ci`. CLI examples below assume the skill directory as the working directory.

## Author a deck

1. Identify the audience and what they should understand, decide, or do. Use supplied sources and brand constraints. Ask a question only when the answer changes the work. Carry reasonable assumptions into the draft. Generate the brief into the deck's working folder.

   ```bash
   python3 scripts/present.py brief --topic "Deck topic" --prompt "Original request" \
     --slides 7 --profile auto --output /absolute/path/to/deck/brief.json
   ```

2. Author `outline.json`. Copy the chosen route candidate's `style_preset` and `grammar_id` into `deck_style.style_preset` and `deck_style.composition_grammar`. Copy the readability contract from `outline_contract.deck_style`. The route suggests a visual structure. The audience's question and the evidence determine the slides.

   Read the titles in sequence. For a decision, can someone identify the proposed action, its basis, and the uncertainty? For an explanation, does each title advance understanding? “Most repairs occurred after the first inspection” tells the reader what to look for. “Maintenance results” leaves the reader to find it. Use the former kind of title when the evidence supports it.

   Design the slide that carries the argument first. If the question is “which is larger, and by how much?”, show the values on a common scale with direct labels. Put the common denominator beside the chart. If readers need to look up several fields for a specific case, give them a table. For a qualitative story, give the decisive observation, quotation, figure, or example the most space. Use ordered steps for an actual procedure.

   Use space to show relationships. Keep a headline close to the chart or statement it introduces. Put the qualification beside the value it qualifies. Give the main exhibit room to read across a meeting table. If content occupies one corner or a sidebar is empty, reallocate that space or choose a simpler layout. A slide with one strong point can keep a generous outer margin. Add detail only when it helps the audience answer the question. Keep type and alignment consistent as the emphasis moves from evidence to interpretation to action. When a layout feels generic, inspect a relevant [rendered example](references/visual_reference_catalog.md) and borrow the way it groups or emphasizes information. Preserve source values, units, attribution, and usage permissions.


3. Validate, build, and render. Rebuild from the outline and any data or figure scripts when edits are needed.

   ```bash
   python3 scripts/present.py validate --outline /absolute/path/to/deck/outline.json
   python3 scripts/present.py finalize --outline /absolute/path/to/deck/outline.json \
     --output /absolute/path/to/deck/output.pptx --qa-dir /absolute/path/to/deck/qa
   ```

Use `auto` with any model. For a quick draft or an author who needs concrete payload examples, `fast` supplies one route and a starter. Use `balanced` for a small choice of routes or `quality-first` for difficult synthesis. Every profile supports a single author. For a model that starts inventing layout fields, retrieve the one relevant [outline schema](references/outline_schema.md) section and validate an actual slide. For a model that produces only a plan, continue through the requested artifact and render. More [profile and handoff guidance](references/model_adaptive_workflow.md) is available when needed.

## Review at presentation size

Read `finalize_receipt.json` and use `repair_packet.json` for slide IDs, source fields, and measured failures. Open the contact sheet at thumbnail size. Which object attracts the eye on the evidence slide? Can a reader see the main comparison before reading the labels? If a header, repeated panel borders, or a large empty area draws attention away from the finding, revise the exhibit or hierarchy. Then inspect each slide at readable size for alignment, legibility, qualifications, and fidelity to the original sources. An attractive chart can still use the wrong denominator.

Keep titles at 28 pt or larger, body at 16 pt, supporting text at 13 pt, and captions and metadata at 9 pt under the ordinary readability contract. Reallocate space, split crowded material, or simplify a label while preserving its meaning. Rebuild and inspect changed slides and the final sequence. For audited delivery, record an actual inspection with `scripts/visual_review_receipt.py`. If rendering is unavailable, deliver the source and available static results and identify the outstanding visual check.

## References by task

- [Deck creation](references/deck_creation.md) for detailed commands and [design contract](DESIGN.md) for alignment, type, and composition.
- [Data and figures](references/reproducible_workflow.md) for reproducible CSV, Excel, and figure bindings.
- [Style references](references/style_reference_catalog.md) when the design direction is open. Use `present.py audition` on the same content if seeing the alternatives would resolve a choice.
- [Visual review](references/visual_qa_prompt.md) for a rendered critique and [benchmark protocol](references/benchmark_protocol.md) for a controlled comparison.
