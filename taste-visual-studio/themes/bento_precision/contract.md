# Theme Contract: `bento_precision` (现代高密度仪表 · 柔光便当 Light ↔ Linear 暗黑 Dark)

## 1. Visual Material DNA
- **Dual Mode Unified Family**:
  - `data-mode="light"` (Apple Bento Soft): Soft mist grey ground (`#F5F5F7`), clean white rounded bento tiles (`16px` radius), gentle layered elevation, calm sapphire (`#0071E3`) & emerald (`#059669`) highlights.
  - `data-mode="dark"` (Linear Precision Telemetry): Deep carbon ground (`#0B0D12`) with subtle top cool wash, `1px` crisp translucent borders (`rgba(255,255,255,0.09)`), indigo (`#818CF8`), emerald (`#34D399`), and coral (`#FB7185`) semantic profiling accents.
- **Information Density**: Asymmetric bento grid combining one hero KPI tile, an interactive profiling/control tile, and compact metric cards — never equal 3-column generic marketing cards.

## 2. Signature Interaction Grammar
- **Instant Light ↔ Dark Mode Switch (`TVS.bindModeToggle`)**: Preview buttons show real light/dark swatches directly on the toggle.
- **Interactive Profiling Waterfall (`TVS.renderWaterfall`)**: Hovering or clicking any execution stage highlights its start offset, duration, and share in a crisp inline probe readout.
- **Preset Segmented Switch + Smooth Scrubber**: Switch instantly between baseline vs. optimized presets or scrub parameters live.

## 3. Motion Physics (`crisp_precision`)
- **Curve**: Brisk, engineered deceleration `cubic-bezier(0.22, 1, 0.36, 1)` (`180–220ms`) on explicit properties (`width`, `transform`, `background-color`, `border-color`).
- **Prohibitions**: NO `steps()`, NO `transition: all`, NO excessive blur glows (`> 24px`).

## 4. Still Export (`?export=still`)
- Hide interactive mode switchers and render the chosen default mode (`light` for print/Obsidian light, `dark` for dark decks) with the waterfall probe pinned to the bottleneck stage.
