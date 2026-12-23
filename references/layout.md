# Layout decisions for scientific figures

## Data, distributions and effects

Make the question legible from the panel headings alone. Use one short heading per distinct reading task, with a panel letter in the same position. If the reader needs to see both overlap and an effect ranking, try placing the joint raw plot above a distribution on a shared numeric axis and putting the effects in a separate full-height column. Compare against a layout with the ranking first. Prefer the latter if decisions depend only on ordering. Keep all samples. Use shape plus color when the scatter is dense.

A raw strip can hide where observations pile up. When a continuous distribution has adequate support, try a raincloud with a light density silhouette, a compact median/IQR mark and a row of actual observations. Keep the measurement coordinate exact. Bind a group's name and its median to the same row. State the summary and smoothing method. Compare group densities on the same scale and use the same bandwidth in the same measurement units. Explain if density is normalized within each group. Verify appearance under a bandwidth change before treating a visible bump as meaningful. Do not add smooth densities for tiny samples, categorical counts or censored measurements. Use raw dots or an empirical cumulative distribution when smoothing is misleading.

For many signed contrasts, use an aligned dot column with a single zero reference and an aligned numerical column. Use stems only when length from the reference is informative. Retain uncertainty if supplied. Avoid implicit confidence intervals from decorative lines.

## Matched fields and independent units

Align the crop, orientation and scale bar across registered channels. A serial section is not the same field. Keep each assay's units and legend visible, sharing a scale only for commensurate values. Compare an equal-width row of channels with a layout grouped by specimen. An adjacent patient-level estimate needs its own axis and sample count. Avoid lining up one patient's mark under each channel unless it is a real pairing.

Use matching locations for genuinely aligned embeddings or coordinates only. For independently fitted embeddings, preserve the population labels but do not imply that distances or screen positions correspond across fits.

## Two ways to show a merge

**Map-centered.** If a spatial pattern or transformed object carries the message, keep the sources compact. Use the same geometry and orientation before and after the transformation. Highlight matching identifiers at the input and through the merge. Give most area to the transformed object. Keep its legend adjacent.

**Step-centered.** For a reader who needs to reproduce the method, use three stages with short headings, aligned edges and explicit merge points. Show a small worked example and map it to the output. Make the source of each label traceable after merging. Avoid a separate card for every object.

Decide by testing one question. Can a first-time reader trace an input to an output and say what still requires verification? Neither layout implies validated biology. Distinguish missing from low signal in both. For ambiguous requests, choose by stated audience or show both if asked. Keep these choices provisional outside the tested task.
