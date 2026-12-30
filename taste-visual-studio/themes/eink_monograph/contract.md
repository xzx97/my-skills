# Theme Contract: `eink_monograph` (电子墨水屏 · 纯粹灰墨专著)

## 1. Visual Material DNA
- **Mode**: `data-mode="mono"` — Warm e-ink pulp grey `#ECEBE5`, subtle lead-pencil ink `#3E3E3A`, secondary ink `#75746E`, quiet surface `#E3E2DB`.
- **Zero-Color Restraint**: Deliberately monochrome. No saturated accents whatsoever; hierarchy comes purely from serif typography, italics, rules, and whitespace.
- **Academic Artifacts**: Classic LaTeX Booktabs three-line tables (`1.5px` top/bottom rule, `1px` header rule, zero vertical borders) and centered italic mathematical equations.

## 2. Signature Interaction Grammar
- **Interactive Booktabs Table (`TVS.bindBooktabs`)**: Clicking any row highlights that configuration in soft graphite (`#DCDbd3`) and updates the live theorem takeaway beside/below the table.
- **Proof Sketch Drawer (`TVS.bindDrawer`)**: Quiet underlined disclosure (`▸ 展开证明草图`) that unfolds a formal italic *Proof.* block with left hairline rule and QED square `◻`.

## 3. Motion Physics (`eink_snap`)
- **Curve**: Ultra-short `120ms ease-out` crisp contrast refresh — evoking an e-ink screen update rather than glossy UI animation.
- **Prohibitions**: NO bouncy curves, NO drop shadows deeper than `4px`, NO colored glows.

## 4. Still Export (`?export=still`)
- Automatically unfolds the Proof Sketch drawer if `data-still-open="true"` so the exported summary image preserves the complete mathematical proof.
