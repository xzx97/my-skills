# Theme Contract: `editorial_atelier` (钢笔淡彩 · 杂志知识分子风)

## 1. Visual Material DNA
- **Mode**: `data-mode="cream"` — Heavy uncoated warm cotton watercolor paper (`#F6F3EB`), generous negative space (`>= 40%`), zero outer card borders or badge pills.
- **Color From Materials**: Charcoal drawing ink (`#1E1D1B`), terracotta watercolor wash (`#B84A39`), soft ink wash (`#5E6163`), warm wood ruler ochre (`#C6A468`).
- **Editorial Typography Pairing**:
  - English terms in bold **Italic Editorial Serif** (`Georgia Italic` / `Palatino Italic`);
  - Chinese display title in crisp **Song / Ming Serif** (`Songti SC`, `Noto Serif CJK SC`);
  - **One signature short terracotta rule** (`38px × 2.5px`, `#B84A39`) separating headline from takeaways;
  - Clean medium-bold **Sans-serif** subhead (`#262422`) and muted warm graphite body (`#5B5750`).
- **Deluxe Spot Art (Optional Nano Banana Prompt Formula)**:
  > `Minimalist editorial spot illustration on solid warm cotton cream background #F6F3EB, delicate crisp black fineliner pen line art with translucent terracotta (#B84A39) and soft charcoal watercolor washes, <SUBJECT>, Monocle and Kinfolk magazine cover aesthetic, generous clean #F6F3EB margin, no text, no border`

## 2. Signature Interaction Grammar
- **Editorial Underline State Switcher**: Quiet bottom-hairline text selectors (`优化前` / `静态图` / `+RTC`) with zero chunky pill buttons.
- **Linked Watercolor Swatch Illustration**: Switching states dynamically adjusts the translucent watercolor wash levels and fineliner annotations inside the inline SVG spot illustration.
- **Footnote / Editorial Colophon**: Clean horizontal hairline footer with numbered takeaways.

## 3. Motion Physics (`pen_and_wash`)
- **Pen Line Drawing**: Fine ink contours draw in gracefully via `stroke-dashoffset` (`650ms cubic-bezier(0.22, 1, 0.36, 1)`).
- **Watercolor Wash Bleed**: Translucent wash layers bloom softly via `opacity` + subtle scale (`480ms ease-out`).
- **Prohibitions**: NO `steps()` pixel choppiness, NO heavy drop shadows (`> 8px`), NO rounded pill chrome.

## 4. Still Export (`?export=still`)
- Complete all pen stroke animations instantly (`stroke-dashoffset: 0`), hide interactive switcher hint text, and preserve the exact magazine cover negative space ratio.
