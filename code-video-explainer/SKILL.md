---
name: code-video-explainer
description: >-
  Audio-First programmatic technical explainer video pipeline for mathematics,
  physics, control theory, and robotics: generates timed TTS narration and
  frame-exact timeline.json / SRT before rendering, selects between Blender 5.2+
  bpy (Cycles OptiX / EEVEE 3D studio, clay diorama, or X-Ray blueprint),
  Remotion + Three.js + KaTeX (interactive 3D/HUD), or MuJoCo + Manim + FFmpeg
  (physics + dynamic math with 8x Manim speedup rules), and enforces keyframe
  contact-sheet visual self-checking before final export. Use whenever the user
  says 做技术讲解视频 / 数学动画视频 / 机器人科普视频 / Blender 视频 / Manim 视频 /
  Remotion 视频 / Audio-First 视频 / programmatic explainer video / code video
  explainer.
---

# Code Video Explainer（代码驱动的 Audio-First 硬核技术视频流水线）

Use this skill to produce geometrically exact, crisp-formula technical explainer videos (1080p) without uncontrollable pixel-video hallucination.

The helper CLI [video_pipeline.py](./scripts/video_pipeline.py) (Python 3.10+ stdlib only) handles storyboard scaffolding, `edge-tts` (auto-falling back to `uvx edge-tts`) + `ffprobe` audio-first timeline/SRT generation, keyframe contact-sheet extraction, and FFmpeg video+overlay+subtitle muxing. For high-craft 3D scenes, import [blender_kit.py](./scripts/blender_kit.py) inside headless Blender 5.2+ (`blender -b --factory-startup --python <scene.py>`).

## 1. Choose the Right Rendering Route

| Route | Stack | Best For | Key Render Settings |
| :--- | :--- | :--- | :--- |
| **Route A (Modern 3D / Interactive HUD)** | **Remotion + Three.js + KaTeX** | Live synchronized 2D/3D web cards, interactive matrices, UI-style explainers | Headless Chrome with `--gl=angle-egl` or `--gl=swangle` |
| **Route B (Real Physics + Dynamic Math)** | **MuJoCo (EGL offscreen) + Manim + FFmpeg** | Kalman filters, control dynamics, RL/VLA rollouts with live probability/formula overlays | Render MuJoCo via `MUJOCO_GL=egl`, composite split-screen with Manim via FFmpeg `hstack` |
| **Route C (Cinema 3D PBR / Stylized)** | **Blender 5.2+ (`bpy` + `blender_kit.py`) + optional Manim/KaTeX RGBA overlay + FFmpeg** | Industrial studio hardware breakdowns, URDF/STL/GLB robots, MuJoCo-baked physics re-rendered with real lighting/DoF, warm clay dioramas, X-Ray blueprints | `CYCLES` + `OPTIX` GPU + `use_persistent_data = True` + `AgX` tone mapping (24–48 samples + OptiX denoiser; faster than headless EEVEE on NVIDIA RTX!) |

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
- **Blender 5.2+ (`bpy`) Guardrails (Route C)**:
  - Import `blender_kit.py` (`sys.path.insert(0, str(Path.home() / ".gemini/config/skills/code-video-explainer/scripts"))`) for tested `setup_render`, `apply_style_preset("studio" | "clay" | "blueprint" | "drafting_ink" | "exploded_cutaway")`, `add_camera_rig`, `add_line_art_overlay` (Blender 5.2 Grease Pencil v3 `LINEART`), `add_gear_ring`, `add_half_shell_cylinder`, `add_dashed_axis`, `load_timeline`, `scene_frames`, and `smooth_all_keyframes`.
  - **Blender 5.2 Grease Pencil Line Art (`drafting_ink`)**: Place scene geometry in a dedicated `"Subject"` collection (`get_or_create_collection` + `move_objects_to_collection`) and target `add_line_art_overlay(source_collection=subject_col)` so cyclorama/floor planes never get inked; note Blender 5.x uses `mod.radius` (not legacy `thickness`) and renders natively in both `CYCLES` and `BLENDER_EEVEE`.
  - **Blender 5.x Layered Actions**: Never access deprecated `action.fcurves` directly — use `blender_kit.iter_action_fcurves(action)` / `smooth_all_keyframes()`.
  - **Engine Identifiers**: Use `"CYCLES"` (preferred on NVIDIA RTX with OptiX denoiser + `use_persistent_data = True`) or `"BLENDER_EEVEE"` (4.x `BLENDER_EEVEE_NEXT` was renamed back to `BLENDER_EEVEE` in Blender 5.0).
  - **Compositing 2D Equations/HUD**: Do not force complex CJK/LaTeX typography into Blender 3D text; render crisp 3D frames in Blender, optionally render 2D formulas/HUD with transparent alpha (`manim -t` or HTML/Remotion), and combine via `video_pipeline.py mux --video frames/ --overlay hud.mov --audio build/audio/narration_full.mp3 --subtitles build/audio/subtitles.srt`.
  - **Reuse Real Models**: Import existing `.stl` / `.glb` / URDF meshes for complex robots instead of hand-coding raw vertices; use `blender_kit` primitives (`add_torus_ring`, `add_vector_arrow`, `add_curve_ribbon`) for clean overlays and motion cues.
- **Manim 8x Speedup Invariant (Route B)**:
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

Fix all visual defects before launching the final render + audio/subtitle mux:

```bash
python3 "$HOME/.gemini/config/skills/code-video-explainer/scripts/video_pipeline.py" mux \
  --video build/frames \
  --audio build/audio/narration_full.mp3 \
  --subtitles build/audio/subtitles.srt \
  --fps 30 \
  --out build/final_1080p.mp4
```

## Verification

Run offline CLI self-tests:

```bash
python3 "$HOME/.gemini/config/skills/code-video-explainer/scripts/video_pipeline.py" --self-test
```
