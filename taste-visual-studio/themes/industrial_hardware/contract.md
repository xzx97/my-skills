# Theme Contract: `industrial_hardware` (博朗 / TE 工业硬件面板)

## 1. Visual Material DNA
- **Mode**: `data-mode="panel"` — Milled anodized warm grey chassis (`#EAE8E2`), precision dot-matrix backdrop (`#E9E7E1`), recessed dark olive-black LCD readout (`#232522`), **RAL Signal Orange (`#FF4F00`)** active controls, and emerald status LED (`#10B981`).
- **Tactile Realism**: Subtle top-highlight bevels and inset LCD recess shadows; crisp monospace instrument labeling.

## 2. Signature Interaction Grammar
- **Discrete Stepper Matrix (`TVS.bindHardwareStepper`)**: Tactile mechanical buttons (e.g., `1 / 2 / 4 / 6 / 10` steps) with active signal-orange detent state.
- **Physical Rocker Switches**: Toggle switches (`SW-A`, `SW-B`) with miniature embedded LED dots that illuminate when engaged.
- **Recessed LCD Readout**: Fixed-width zero-padded instrument readouts (`042 MS`, `28.5 HZ`) directly above the hardware switches.

## 3. Motion Physics (`spring_detent`)
- **Curve**: Tactile mechanical click-and-detent `cubic-bezier(0.34, 1.45, 0.64, 1)` (`140ms`) with physical `translateY(1.5px)` press depression on `:active`.
- **Prohibitions**: NO `steps()` pixel choppiness, NO sloppy purple/pink gradients.

## 4. Still Export (`?export=still`)
- Keep all LCD metrics, engaged rocker switches, and illuminated status LEDs razor-sharp as a finished technical instrument spec sheet.
