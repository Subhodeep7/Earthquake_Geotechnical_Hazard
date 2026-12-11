# Source evidence review — 1 December 2026

## Kumamoto radar timing: newly supported

Kobayashi et al., *High-resolution image on terminus of fault rupture: relationship with volcanic hydrothermal structure*, https://doi.org/10.1093/gji/ggae435, section 2.1, explicitly identifies ALOS-2 acquisitions on 15 and 29 April 2016 and two viewing geometries. This resolves the earlier lack of article-level acquisition-date evidence. It does not by itself establish alignment with every failure in the combined earthquake-sequence inventory, nor document the TIFF datum or exact-zero encoding. Keep the combined timing/alignment gate incomplete until label timing is reconciled.

The same section describes masked incoherent regions and combining other SAR methods in merged products. This is not evidence that every exact zero in the released unwrapped TIFF is nodata. Do not substitute merged or modeled displacement for the two prescribed observed interferograms.

## Kumamoto label independence: conflicting descriptions

The original NIED release, https://www.bosai.go.jp/mizu/dosha.html, explicitly describes comparison of pre/post aerial photographs, satellite images and airborne SAR images. It also warns of limited field checking. In contrast, section 4.1.1 of https://doi.org/10.1186/s40623-026-02415-w describes the NIED component as based only on aerial photographs and the Sakai component as primarily aerial photographs and airborne laser surveys.

This discrepancy is material. Airborne SAR imagery is not automatically the same product as satellite InSAR displacement, so this finding does not demonstrate leakage. However, independence cannot be certified solely from the later description. Clarification must identify the inputs used for the exact NIED release incorporated in GSI meshes and whether any tested displacement product informed mapping or masks.

GSI's source inventory page, https://gisstar.gsi.go.jp/research_SGDAS/Inventory.html, confirms separate sources inside Aso (Sakai/NILIM) and outside Aso (NIED), with manual removal of debris-flow portions. The source-organization field must remain in the audit, excluded from predictors. A subset-only external study would require an explicit prospective protocol amendment and a justified survey footprint, not selection based on performance.

## Decision

External test remains ineligible. Record radar acquisition dates as supported, inventory provenance as documented but independence unresolved, and retain unresolved CRS, zero semantics, label-event alignment and positive-class coverage. No new training or external inference was performed in this review.
