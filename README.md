# Reproducing AI governance indicators in the South African financial sector

**Version 1.0 — computational reproducibility package, 22 December 2026**

This study checks whether published AI-governance survey percentages can be reconstructed from the regulator's public workbook. It does not establish the original authors' data-cleaning rules, claim an error by the regulator, or audit whether institutions' AI controls are effective.

## Key result
| Scenario | Rows | Published rounded indicators reproduced (of 14) | Exact risk-management selection |
|---|---:|---:|---:|
| Original workbook rows | 228 | 6 | 112/228 (49.12%) |
| Remove matching full normalized rows | 220 | 12 | 109/220 (49.55%) |
| Remove matching first 215 normalized fields | 218 | 11 | 108/218 (49.54%) |

The published risk-management figure is 68%. Alternative interpretations tested here do not establish which source-record selection or category mapping was used. The union of four related categories produces 148/228, 143/220, and 142/218 respectively, and must not be confused with the exact category. Counts are worksheet rows, not verified distinct institutions. All 42 indicator results were rerun from the archived source and exactly matched the original output; six unit/regression tests passed. This is a computational verification, not external peer review.

## Reproduce locally
1. Download the original official workbook from the source page in data/README.md. Do not redistribute it. Place it at the filename in that document.
2. Install the pinned dependency in a virtual environment, preferably Python 3.12 or 3.13.
3. From this directory:

```sh
python -m pip install -r requirements.txt
python analysis/reproduce.py "data/Artificial Intelligence in the South African Financial Sector_Final.xlsx" --output-dir local_results
python -m unittest discover -s tests -v
```

Compare the generated indicators.csv and sector_summary.csv with results/. The original code also writes row-linkage records and a detailed summary; these must remain local. The provided aggregate summary substitutes matching counts for row references. This repository deliberately excludes the original workbook and source PDFs, row-level linkages, private validation materials, and manuscript versions. Obtain source data afresh from the official site.

## Limitations
- Normalized cell equality is a sensitivity assumption, not a proved duplication rule.
- Differences may reflect source transformations, questionnaire/category mapping, rounding, response inclusion or other unavailable analytic choices.
- Questionnaire and displayed figure do not have identical category definitions.
- Survey responses are self-reported.
- Sector-level model-risk intervals are descriptive binomial reference intervals, not estimates from a random probability sample.
- The unresolved discrepancy is a prompt for methodological clarification; it is not proof of wrongdoing.

## Manuscript
Williams Stonard Kaphika — independent researcher (ORCID: 0009-0009-1568-666X). The accompanying manuscript is being prepared for public preprint deposit. This code package is not a journal acceptance or a peer-reviewed publication.
