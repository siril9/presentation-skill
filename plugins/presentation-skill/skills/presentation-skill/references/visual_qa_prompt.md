# Reviewing the rendered slides

Open the contact sheet to read the story in sequence and compare recurring alignments. Open each slide at presentation size to inspect the exhibit, text, contrast, and source footer. A PDF or PowerPoint viewer can help confirm a suspected rendering difference.

For a decision deck, locate the decision and the evidence that bears on it. For a teaching deck, check whether the example actually explains the concept. For a scientific slide, read the units, sample or denominator, and any caveat alongside the result. Compare decision-critical numbers to the supplied source.

Describe an observed problem precisely enough for someone else to repair it. For example, “Slide 3 clips the units after the last x-axis tick. Widen the plot area and re-render.” Report a clean inspection when appropriate. Rebuild after source edits and inspect the affected slides and final sequence.

The author can do this review. For a second reader, share the audience, intended outcome, source evidence, and render paths. This command prints an inspection prompt with absolute slide image paths.

```bash
python3 scripts/render_slides.py --input deck.pptx --outdir renders --emit-visual-prompt
```

The standard finalizer also produces a contact sheet and deterministic geometry, text-retention, and readability reports. For audited delivery, use `scripts/visual_review_receipt.py` to bind the reviewer’s actual inspection to the exact deck and renders.
