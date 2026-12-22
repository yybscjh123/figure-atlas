# From observation to mark

## Measurements
Record the row unit and the independent replicate separately. Repeated spots, cells or genes do not increase the number of patients. Recompute denominators and group sizes after every join. State whether a legend encodes groups, continuous magnitude or missingness. Use common axes for direct comparisons. For signed estimates show a visible neutral reference and declare the subtraction order. Put numeric labels on the few values that answer the question. Preserve outliers. Never jitter the measurement dimension. If jittering a categorical axis, seed it. Show points with transparency or an alternative encoding when overlap is itself evidence. Do not invent an interval or p-value.

- Counts or outcomes by arm: preserve denominators and censoring. Use paired trajectories only for genuine links.
- Effects across features: compare estimates on an aligned scale. Separate group and sign semantics. For ratio measures consider a log scale centered at one.
- Spatial: use a shared origin, aspect ratio and orientation. Check registration and scale bars against metadata. Make unsupported locations visually distinct from zero and low signal. Label a schematic if it does not use measured positions.
- Embeddings: keep coordinates stable across subsets; avoid interpreting arbitrary distances as time. Never paint a cluster not supplied by analysis.

## Workflows and mechanisms
Write a small edge list before drawing. Distinguish data flow, causal action, physical interaction and association. Do not imply causal direction from co-occurrence. An arrow between procedures means processing, not regulation. Trace one object through every branch. Keep its identifier or pictorial identity stable. Preserve provenance through merges. Use a cutaway, magnification, repeated geometry or matched marks to show a transformation. Remove decorative boxes until the reading order breaks. Keep illustrated examples visibly different from measured outputs. Do not invent evidence.

## Reproduction and review
Use an explicit canvas, relative paths, predictable fonts and vector text. For Matplotlib use svg.fonttype='none' and pdf.fonttype=42. Avoid tight cropping when a fixed physical size is requested. For R use svglite and cairo_pdf if available. Begin around 7–9 pt at final size; inspect actual legibility and adapt. Keep source objects separately addressable; never flatten data panels for convenience. Build aligned SVG groups with descriptive IDs for later revisions. Render a copy, compare PDF dimensions and point counts to source, verify grayscale, and check that exported fonts have not shifted. For a revision, log affected groups and verify unchanged values and unaffected artwork. Never send unpublished figures to a remote renderer without permission.
