---
name: figure-atlas
description: Design, revise or audit editable scientific figures using visually inspected reference images and reproducible evidence. Use for 科研绘图、论文组图、机制图、空间组学、Graphical Abstract、R/Python 数据图, biological methods diagrams and figure benchmarks. Supports Chinese briefs and English artwork.
---

# Figure Atlas

Draw the actual figure. For a design-only request stop at the requested stage. Prefer the user's language for discussion and the requested manuscript language for artwork.

## 1 · Freeze the claim

Write a one-sentence question, a supported answer or proposed process, and one tempting but unsupported inference. Fix the destination width, read order, observation unit, missingness, group order, signs and units. Pin all analysis choices to the brief or source code. Ask only about missing choices that would change the evidence. For a new manuscript, keep a project-local style record across panels. Never send private input, titles or patient labels to a reference service.

## 2 · Look before designing

Read [the reference protocol](references/visual.md). Use supplied images first. Otherwise search for a comparison structure and an illustration technique separately. Run `python scripts/atlas.py spatial --section hero --limit 6` or use a relevant topic and local JSON. Inspect actual pixels in at least two distinct relevant examples when available, never infer a visual property from a caption or palette. Track which examples were actually seen, their links, what to borrow, and one thing to reject. If images cannot be opened, use the protocol's fallback and disclose. Never paste a reference into the result.

Translate vague aesthetics into a concrete design: relative panel areas, one dominant mark, a common alignment or coordinate, ink hierarchy, and a purposeful exception. Compare two structurally different thumbnail plans. Choose one by the reader's task. If the user asks to select a direction, show alternatives before production. Otherwise proceed. For blinded comparisons keep alternatives outside the submitted image and follow the shared budget.

## 3 · Build from evidence

Read [production notes](references/production.md) for the appropriate route. Give important evidence the largest uninterrupted area. Let visual position do work that repeated legends or prose would otherwise have to do. Avoid a row of equal cards, repeating headings, ornamental icons, gradients unrelated to data, badges and generic dashboard chrome. Make an original composition.

- Data: draw from source rows with executable R/Python code. Check transformed values separately. No image model for data, axes, anatomy measurements or statistical claims.
- Diagram: map entities, operations and allowed directed edges. Draw vectors with real editable labels and independently addressable parts. Use a pictorial change of state where useful. Illustrative generated art is optional only when allowed by the brief and destination. Keep any generated asset distinct from observed imagery.
- Mixed: reserve fixed panel bounds for the data. Compose the diagram and the untouched data outputs in physical units. Do not send a final quantitative figure through image generation.

## 4 · Review the rendered object

Run `python scripts/preflight.py figure.svg --mm WIDTH HEIGHT` with actual sizes. Inspect the actual render at intended size, grayscale and thumbnail. Test both a five-second reading and a detailed reading. Check for overlapping labels, tiny legends, ambiguous joins, clipping, crowded ticks and unsupported inference. A script cannot certify those. Compare every key number or edge with the input. Correct the most serious defect, regenerate outputs from source, then recheck. State anything unverified.

Deliver the figure, editable master, preview, code and concise notes including assumptions, sources, visual choices, meaningful checks, and limitations. Give a short caption stating what the figure supports. Do not describe general house settings as verified journal rules.
