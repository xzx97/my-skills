# Taste Craft Guardrails (Distilled for Knowledge Visuals & Interactive Explainers)

Adapted from the core craft principles of `Leonxlnx/taste-skill` (v2.6) and tailored specifically for **dense technical summaries, research explainers, and reusable personal frontend assets** in Chinese & English.

---

## 1. Opening & Information Hierarchy

- **Three-Second Read**: The primary subject, core finding, and visual anchor must be clear within three seconds at rest. Never bury live content beneath a generic `100vh` marketing hero banner.
- **One Dominant Visual Idea**: Let one strong visual metaphor or typographic hierarchy carry the page (e.g., an ink-wash mountain contour encoding latency, a single interactive Booktabs ablation table, a live waveform, or a clean pen-and-watercolor spot illustration).
- **Evidence Over Slogans**: Replace AI filler (*"seamless"*, *"elevate"*, *"unleash"*, *"next-gen"*, *"reimagined"*) with concrete numbers, denominators, physical mechanisms, and honest trade-offs. Never invent metrics or fake precision.
- **No Shallow Conclusion Cards for Deep Topics (Distill Standard)**: For paper deep-dives, algorithms, or control/physics mechanisms, a single screen of 3–4 bullet conclusions is unacceptable. Build a multi-chapter **Explorable Essay** (4–6 chapters, sticky TOC, ≥2 real playable causal simulators/microscopes, collapsible formal derivations/proofs, full multi-tab benchmark tables including ablations & negative results, and an honest engineering-pitfalls audit). Ensure Unicode combining diacritics (such as `δ̂`/`λ̂`) never produce font tofu boxes — use styled CSS `<span class="hat">` or clean ASCII-safe accents in SVG.

## 2. The Anti-Slop Ban List (Enforced by `visual_studio.py lint`)

Any generated visual summary or interactive HTML fails review if it exhibits these boilerplate patterns:
- **Decorative Eyebrow Kickers & Fake Numbering**: Do NOT prefix headings with decorative `01 /`, `02 /`, `[ 01 / 04 ]`, or tracked-out `ALL CAPS` monospace eyebrows above every title (sequence numbers are allowed only for genuine ordered procedures).
- **Badge / Pill Pollution**: Do NOT attach non-interactive rounded capsule tags/chips above headings, over illustrations, or inside summary cards. Reserve pill/bordered shapes strictly for real interactive toggles or genuine semantic table states.
- **Card-Inside-Card Cages**: Separate hierarchy with whitespace, typography scale, `1px` hairlines, or subtle surface shifts — never wrap bordered cards inside bordered cards inside bordered cards.
- **Equal 3-Column Feature Slop**: Avoid dropping into identical vertical 3-card icon-title-paragraph rows after the opening block. Vary rhythm with asymmetric splits, margin notes, full-width visual stages, and compact tables.
- **Fake Telemetry & Neon Glow**: No synthetic pulsing `"LIVE"` dots, no unprompted purple/indigo neon gradients, no heavy multi-color drop-shadow glows.
- **Typography Hygiene**: At most **2 font families** per page (use `font-variant-numeric: tabular-nums` instead of sneaking in a 3rd monospace font unless the theme explicitly centers on technical/code readouts). Keep body prose `<= 65ch` and readable (`>= 13px`).

## 3. Color From Real Materials

Derive every palette from physical surfaces and light:
- Cotton watercolor paper (`#F6F3EB`), raw Xuan paper (`#F4F0E6`), warm sage study paper (`#F7F5EF`), e-ink pulp (`#ECEBE5`), warm charcoal lamp light (`#232220`), anodized aluminum (`#E9E7E1`), classic OS bitmap grey (`#D6DBE0`), or deep carbon console (`#0B0D12`).
- Low-contrast academic themes MUST avoid pure `#000000` black text and jarring high-chroma red/blue/neon collisions.

## 4. Interaction & Motion Physics Discipline

- **Start Alive**: Open directly on a working, meaningful state — never an empty placeholder waiting for input.
- **Controls Beside Results**: Every slider, switch, or mode selector sits immediately next to the graphic or readout it mutates.
- **Preview Real Differences**: Buttons that switch visual skins or themes (e.g., Classic OS vs. GameBoy, Light Bento vs. Dark Linear) preview the actual color/tone difference directly inside each button.
- **Style-Bound Motion Physics**:
  - Never use `transition: all` — always animate explicit properties (`transform`, `opacity`, `stroke-dashoffset`, `background-color`).
  - Match easing to the physical material: `steps(N)` for pixel OS, slow ink-bleed ease-out for Xuan paper, spring detent for hardware switches, near-static quiet transitions for academic reading.
  - Always honor `@media (prefers-reduced-motion: reduce)` by jumping cleanly to the final state.

## 5. Dual-Scale Visual Verification (`check` & `export`)

Never ship an HTML explainer or exported summary card blind:
1. **Quarter-Scale Balance Check (1/4 size)**: Step back to inspect figure-ground balance, whitespace distribution, and accidental giant empty voids or cramped edges.
2. **Full-Scale Craft Check (1:1 Desktop + 390px Mobile)**: Inspect CJK line wrapping, formula alignment, SVG label clipping, interactive hit-target spacing, and horizontal overflow (`scrollWidth <= clientWidth`).
3. **Still-Export Audit (`?export=still`)**: Confirm pure interactive hints disappear in export mode, animations freeze at their richest information state, and final compressed image stays crisp at 2× while targeting `< 300 KB`.
