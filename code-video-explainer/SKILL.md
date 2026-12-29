---
name: code-video-explainer
description: >-
  Audio-First programmatic technical explainer video pipeline for mathematics,
  physics, control theory, and robotics: generates timed TTS narration and
  frame-exact timeline.json / SRT before rendering, selects between Remotion +
  Three.js + KaTeX (3D/interactive) or MuJoCo + Manim + FFmpeg (physics +
  dynamic math with 8x Manim speedup rules), and enforces keyframe contact-sheet
  visual self-checking before 1080p export. Use whenever the user says 做技术讲解视频 /
  数学动画视频 / 机器人科普视频 / Manim 视频 / Remotion 视频 / Audio-First 视频 /
  programmatic explainer video / code video explainer.
---

# Code Video Explainer（代码驱动的 Audio-First 硬核技术视频流水线）

Use this skill to produce geometrically exact, crisp-formula technical explainer videos (1080p) without uncontrollable pixel-video hallucination.

The helper CLI [video_pipeline.py](./scripts/video_pipeline.py) (Python 3.10+ stdlib only) handles storyboard scaffolding, `edge-tts` + `ffprobe` audio-first timeline/SRT generation, and keyframe contact-sheet extraction.

## 1. Choose the Right Rendering Route

| Route | Stack | Best For | Key Render Settings |
| :--- | :--- | :--- | :--- |
| **Route A (Modern 3D / Interactive)** | **Remotion + Three.js + KaTeX** | Manipulator Jacobians, manipulability ellipsoids, singularities, SE(3) frames, live synchronized matrix cards | Headless Chrome with `--gl=angle-egl` or `--gl=swangle` for fast deterministic frame capture |
| **Route B (Real Physics + Dynamic Math)** | **MuJoCo (EGL offscreen) + Manim + FFmpeg** | Kalman filters, control dynamics, RL/VLA rollouts with live probability/formula overlays | Render MuJoCo offscreen via `MUJOCO_GL=egl`, composite split-screen with Manim via FFmpeg `hstack` |

## 2. Mandatory 4-Stage Audio-First Workflow

### Stage 1 — Author Storyboard (`storyboard.json`)

Scaffold a starter storyboard:

```bash
python3 "$HOME/.gemini/config/skills/code-video-explainer/scripts/video_pipeline.py" init-script --out storyboard.json
```

Design scenes with concise spoken sentences (15–35 Chinese characters per beat) and explicit `visual_notes` describing exact geometry/equations to animate.

### Stage 2 — Generate Audio & Exact Timeline FIRST (Never Guess Durations)

```bash
python3 "$HOME/.gemini/config/skills/code-video-explainer/scripts/video_pipeline.py" build-audio storyboard.json \
  --out build/audio \
  --voice zh-CN-YunxiNeural \
  --fps 30
```

Outputs inside `build/audio/`:
- `seg_01.mp3`, `seg_02.mp3`, ... (per-scene narration)
- `narration_full.mp3` (padded concatenated master track)
- `timeline.json` (exact `start_s`, `end_s`, `duration_s`, `start_frame`, `end_frame` per scene — **single source of truth** consumed by Remotion or Manim!)
- `subtitles.srt` (frame-aligned captions)

*(Requires `edge-tts` — install via `uv tool install edge-tts` or run inside a `uv` env — plus `ffmpeg`/`ffprobe`.)*

### Stage 3 — Implement Code Animation (Enforcing Speed & Glyph Guardrails)

- **Drive every beat strictly from `timeline.json`** (`duration_s` / `start_frame` / `end_frame`) so narration and visuals never drift.
- **Manim 8x Speedup Invariant**:
  - **NEVER** recreate Pango CJK `Text(...)` inside `always_redraw` (drops to ~3 it/s).
  - Pre-create static labels once; animate changing numbers exclusively with `DecimalNumber` + `add_updater` (runs at 25+ it/s).
- **Typography & Formula Safety**:
  - Never rely on CJK fonts to render Unicode combining diacritics (such as `x̂` or `θ̇`, which often render as tofu/boxes); always render mathematical symbols via `MathTex(r"\hat{x}")` (Manim) or KaTeX (Remotion).

### Stage 4 — Keyframe Visual Self-Check Before Full 1080p Render (Mandatory)

Render a quick low-res preview or 4–6 keyframe PNGs first, then pack a labeled 2×2 contact sheet:

```bash
python3 "$HOME/.gemini/config/skills/code-video-explainer/scripts/video_pipeline.py" contact-sheet \
  --input build/preview.mp4 \
  --out build/keyframes_check.png \
  --samples 4
```

Inspect `build/keyframes_check.png` directly via `read_file` and verify:
1. Zero text clipping or label overlap;
2. Zero missing glyphs / broken combining characters;
3. Balanced 3D lighting, contrast, and clean split-screen alignment.

Fix all visual defects before launching the final 1080p render + audio mux (`ffmpeg -i video_1080p.mp4 -i build/audio/narration_full.mp3 -c:v copy -c:a aac -shortest final_1080p.mp4`).

## Verification

Run offline CLI self-tests:

```bash
python3 "$HOME/.gemini/config/skills/code-video-explainer/scripts/video_pipeline.py" --self-test
```
