# Theme Contract: `academic_sage` (低对比学术 · 暖宣纸鼠尾草 ↔ 暖炭夜读)

## 1. Visual Material DNA
- **Modes**: `data-mode="light"` (A1 Warm Ivory Paper `#F7F5EF` + Muted Sage `#7C9481` + Soft Terracotta `#B38976`) and `data-mode="dark"` (A6 Warm Charcoal Lamp `#232220` + Soft Parchment Ink `#C9C4B8` + Soft Moss `#8DA592`).
- **Low-Contrast Discipline**: NEVER use pure `#000000` black text, pure `#FFFFFF` glaring ground, or high-chroma primary red/blue collisions. Keep accent saturation `< 25%`.
- **Typography**: Editorial serif display (`Georgia`, `Songti SC`, `Noto Serif CJK SC`) paired with calm humanist sans body (`<= 65ch`, `line-height: 1.75`) and `tabular-nums` for quantitative readouts.
- **Surfaces**: Separate structure via `1px` hairlines (`box-shadow: 0 0 0 1px var(--tvs-hairline)`) and faint surface shifts — zero heavy drop shadows, zero neon glows.

## 2. Signature Interaction Grammar
- **Inline Parameter Scrubber (`TVS.bindScrubber`)**: Dragging a continuous parameter or clicking inline underlined variables immediately updates both the formula lower bound and dual comparison metrics.
- **Quiet Marginalia (`TVS.bindMarginalia`)**: Clicking softly underlined terms gently swaps the right-hand margin note without popping modals or breaking reading rhythm.
- **Tri-State Conceptual Tabs**: Switch calmly between `核心直觉` / `数学边界` / `工程启示` inside a soft left-bordered Theorem Callout.
- **Day/Night Toggle**: Compact top-right toggle previewing the paper vs. charcoal swatch directly on the control.

## 3. Motion Physics (`quiet_editorial`)
- **Curve**: Restrained `180ms ease-out` opacity and color shifts ONLY.
- **Prohibitions**: NO bouncy spring overshoots, NO `steps()` pixel jitter, NO idle looping pulses, NO large layout jumps. Reading focus is sacred.

## 4. Still Export (`?export=still`)
- Hide interactive hint copy and slider handles; display the active parameter value cleanly inline and keep the most informative theorem tab + marginalia note open.
