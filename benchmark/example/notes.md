# Nuclear morphology in the WDBC sample

**Caption.** Each symbol in a represents one sample. The groups overlap in radius and texture. The median of the sample-level mean radii is 17.325 for malignant samples and 12.2 for benign samples (b). Among the ten mean features, mean concave points shows the largest signed difference (+2.55 pooled SDs). Mean fractal dimension lies close to zero (−0.03) (c).

## Reproduction

Run `python plot.py ../inputs/wdbc.csv` from this folder, or supply a path to the same CSV. The script writes the SVG, PDF and PNG beside itself. The rendering used Python 3.11, NumPy 2.4.4, Matplotlib 3.10.9 and Arial. Alternative fonts can change label widths. The SVG has named groups and live text. The PDF embeds Arial and Arial Bold.

The source is the Wisconsin Diagnostic Breast Cancer data from `sklearn.datasets.load_breast_cancer`. All ten numeric columns and diagnoses matched scikit-learn 1.9.1 exactly, including row order. There were 569 complete samples (212 malignant, 357 benign). The CSV SHA-256 digest was `318d8634e6f04bf963725650223f4af38ed9d6f6ccc09357459df9af445af1ad`. The figure workflow was Figure Atlas 0.1.0.

## Design and analysis

The main question was where the groups differ and where they overlap. We considered placing a wide ranking above independent distribution plots. That would prioritize a summary over observations. Instead, the scatter leads and shares its radius axis with the raw distributions below. The two groups span a common radius range of 10.95 to 17.85. Packing changes only the vertical spacing of dots in b. The right column uses a neutral color and reports signs explicitly, including a small negative value whose marker straddles zero.

Each difference is the malignant mean minus the benign mean divided by the square root of `(211 × malignant sample variance + 356 × benign sample variance) / 567`. Each variance uses its own n − 1 divisor. Full precision determines the order. Values in c are rounded to two decimals.

## Visual references

Publisher images indexed in the CNS gallery could not be opened. Three alternatives from [HututuWorks/academic-figure](https://github.com/HututuWorks/academic-figure/tree/main/assets/case-atlas) were inspected directly. No reference artwork was reused.

- `0179-two-group-joint-density-marginal-histograms` aligns the horizontal marginal distribution with the scatter. We retained the alignment and omitted fitted contours to keep overlap visible.
- `0093-raincloud-group-comparison` separates raw points from summaries. We retained individual observations and omitted smoothing and significance brackets.
- `0088-cox-forest-plot` aligns a numerical column with estimates. We used a zero reference and omitted intervals and tests.

## Verification and limits

All ten differences agreed with an independent calculation using Python's statistics module within 1e−12. Decimal arithmetic confirmed both medians. The exported SVG coordinates were checked against all 569 pairs in a and all 569 radii in b. The PDF contained 425 orange and 715 blue marks including one key symbol per group, plus ten estimates. Both vector files measure 180 × 120 mm. The SVG contains 54 live text elements, 155 groups and no raster layers. The PNG measures 2125 × 1417 pixels at 300 dpi.

One visual correction pass addressed two issues in the first proof. The lower swarm nearly touched the axis and the two colors had similar gray tones. Moving the distributions up and slightly tightening vertical packing restored clearance. The new colors have greater luminance contrast, with triangle and circle shapes providing another cue. The benign label was brought closer to its points. The regenerated PDF was rechecked in color, grayscale and thumbnail views. No text collision or clipping was found.

Overplotting still limits point counting in dense areas of a. Physical units and patient identifiers were absent from the CSV. These comparisons describe this sample only and cannot establish patient-level independence, diagnostic performance or causality.
