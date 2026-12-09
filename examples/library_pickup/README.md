# Friday evening library pickup

A four-slide decision brief built from a fictional desk log. The reader is a library director deciding whether to extend a pilot. The command below builds the PowerPoint file from the [editable source](outline.json).

![Four slides showing the recommendation, branch pickup totals, limits of the log, and decision at review](contact_sheet.jpg)

## Source brief

> Create four editable PowerPoint slides for the library director to decide whether to extend a Friday evening pickup pilot. In four pilot Fridays, Central logged 48 pickups across 12 staffed hours and East logged 18 across 12 staffed hours. The desk log covers pickups only. No unique-patron count, cost or usual-hours comparison was collected. Use only these supplied figures and clearly distinguish your recommendation from what was measured.

## Rebuild

From the repository root, with the runtime installed, run:

```bash
python3 scripts/present.py finalize --outline examples/library_pickup/outline.json \
  --output /tmp/library_pickup.pptx --qa-dir /tmp/library_pickup_qa
```

## Three versions of the same brief

| Version | What to inspect |
| --- | --- |
| Published v0.14.0 | The bar chart makes the branch comparison visible from across a room. [Slides](published_contact_sheet.jpg) · [Source](published_outline.json) |
| First PR example | The table adds exact rates, but the reader has to find the comparison across two rows. The closing flow gives three tasks equal visual weight. [Slides](first_revision_contact_sheet.jpg) · [Source](first_revision_outline.json) |
| Revised example | Two labeled bars show the pickup totals, with the rates directly below. The limits slide groups what the log measured and what remains unknown. The closing band gives the criterion for continuing. [Slides](contact_sheet.jpg) · [Source](outline.json) |

The first two versions came from separate GPT-6.2 Sol runs with the same prompt. Each author inspected and revised their deck. A blinded GPT-6.2 Astra reader preferred the published chart for a meeting and the first PR table for exact lookup. The third version received explicit design feedback, so it serves as a worked repair.

## What caused the difference

Rebuilding the published four-slide outline on v0.14.0 and on PR commit `fb8b7ef` produced identical rendered images for all four slides. Rebuilding the first PR outline on both versions changed only the table slide, where the PR widened the table and reduced row height. The chart, takeaway about added access, and closing structure had already changed in the authored outline. As a second control, all 24 slides from the three v0.14 scientific release studies rendered identically on those two versions using the same local runtime.
