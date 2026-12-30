# Theme Contract: `ink_wash_xuan` (水墨宣纸 · 淡墨山水)

## 1. Visual Material DNA
- **Mode**: `data-mode="xuan"` — Raw handmade Xuan paper (`#F4F0E6`), 5 traditional grades of ink (焦 `#262523` / 浓 `#42403C` / 重 `#6A6760` / 淡 `#A19D93` / 清 `#DDD7C9`), and **strictly ONE Cinnabar Seal accent (`#B24C3D`)** reserved for the square stamp and the single focal data point.
- **Spatial Poetics**: Generous ink-painting whitespace (`留白`); never surround content in boxy card grids.

## 2. Signature Interaction Grammar
- **Ink-Mountain Curve Metaphor (`TVS.renderInkMountain`)**: Quantitative curves or state transitions are encoded as layered translucent ink mountain silhouettes — jagged steep peaks for high-jitter/unstable states morphing smoothly into serene rolling plains (`峻岭归川`) as the user tunes parameters.
- **Cinnabar Seal Toggle**: Clicking the square seal stamp or ink-border toggles (`凝`/`散`, `融`/`阻`) shifts the narrative title, seal text, and mountain silhouette together.
- **Ink Scrubber (`TVS.bindScrubber`)**: Dragging a continuous control smoothly reshapes the SVG mountain ridges in real time.

## 3. Motion Physics (`ink_bleed`)
- **Curve**: Slow, contemplative ink diffusion `cubic-bezier(0.16, 1, 0.3, 1)` (`420ms–650ms`) — evoking ink soaking gently into fiber paper.
- **Prohibitions**: NO choppy `steps()`, NO energetic spring bounce, NO neon blues/purples, NO pure `#000000`.

## 4. Still Export (`?export=still`)
- Settle all ink fades to `opacity: 1` immediately and keep the ink-mountain horizon + cinnabar seal crisp as a collectible scroll card.
