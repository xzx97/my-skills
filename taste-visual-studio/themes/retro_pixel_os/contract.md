# Theme Contract: `retro_pixel_os` (复古像素 · Classic OS ↔ GameBoy 掌机双皮肤)

## 1. Visual Material DNA
- **Dual Retro Skins**:
  - `data-mode="mac"` (Classic System 7 OS): Dithered bitmap desktop (`#D6DBE0`), crisp white pixel window (`#FAFBFD`), `2px` hard ink outline (`#1A1D24`), zero-blur `3px 3px 0` hard offset shadow, classic horizontal pinstripe title bar, 8-bit cobalt/emerald/vermilion semantic blocks.
  - `data-mode="gb"` (GameBoy Pocket LCD): Olive dot-matrix desktop (`#C5CFA3`), LCD green window (`#D5DFB5`), 4-shade olive monochrome ink (`#1E341A` → `#9BB072`).
- **Hard-Edge Purity**: ZERO `border-radius`, ZERO blurred drop shadows (`blur = 0px` strictly enforced by lint), crisp monospace typography everywhere.

## 2. Signature Interaction Grammar
- **8-Bit Segmented Meter (`TVS.renderPixelBlocks`)**: Quantized block cells (e.g., 20 cells, 1 cell = 10ms) that light up or turn off cell-by-cell rather than smooth fractional bars.
- **Stepped Pixel Buttons (`K-` / `K+`, `GRAPH`, `RTC`)**: Bevel-highlighted tactile buttons that physically step `translate(1px, 1px)` on press.
- **Dual-Skin Toggle With Color Preview**: Title-bar `OS` and `GB` buttons embed miniature color swatches previewing each skin directly on the button.
- **Window Shade Collapse**: Clicking the title-bar close/shade square collapses or expands the window body cleanly.

## 3. Motion Physics (`discrete_steps` — STRICTLY ENFORCED)
- **Curve**: **ONLY `steps(2)` / `steps(4)` discrete frame stepping**!
- **Hard Prohibition (Lint Error)**: NEVER use `ease-in-out` or `cubic-bezier(...)` anywhere inside a `retro_pixel_os` page! Smooth vector interpolation destroys the 8-bit illusion.

## 4. Still Export (`?export=still`)
- Expand window body fully, pause cursor blink cleanly on visible frame, keep crisp 2× pixel borders razor-sharp.
