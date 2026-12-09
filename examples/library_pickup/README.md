# Friday evening library pickup

A four-slide decision brief built from a fictional desk log. The reader is a library director deciding whether to extend a pilot. [View all four slides](contact_sheet.jpg) or [open the editable source](outline.json). The command below builds the PowerPoint file.

## Source brief

> Create four editable PowerPoint slides for the library director to decide whether to extend a Friday evening pickup pilot. In four pilot Fridays, Central logged 48 pickups across 12 staffed hours and East logged 18 across 12 staffed hours. The desk log covers pickups only. No unique-patron count, cost or usual-hours comparison was collected. Use only these supplied figures and clearly distinguish your recommendation from what was measured.

## Rebuild

From the repository root, with the runtime installed, run:

```bash
python3 scripts/present.py finalize --outline examples/library_pickup/outline.json \
  --output /tmp/library_pickup.pptx --qa-dir /tmp/library_pickup_qa
```

## What changed in the comparison

Two fresh GPT-6.2 Sol authors at high reasoning effort received the same brief. One used the published v0.14.0 skill at `efd899c` and one used the proposed workflow. Both rendered four slides, retained the figures and evidence gaps, and proposed a short Central-only extension. Both authors revised their drafts after inspecting the slides. [Published contact sheet](published_contact_sheet.jpg) · [Published outline](published_outline.json) · [Updated outline](outline.json)

A GPT-6.2 Astra reviewer saw just the two sets of rendered images with anonymous labels. It preferred the published bar chart for seeing the difference during a meeting and the updated table for looking up exact rates in a written brief. The updated slide on evidence limits explains why pickup counts cannot establish the number of patrons reached. The review also identified an oversized header and excess spacing in the two-row table. The shared renderer now uses the available width for that sparse table, with shorter rows. The contact sheet above shows the rebuilt example. This is one paired task and one model reviewer.
