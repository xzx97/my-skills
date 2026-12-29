#!/usr/bin/env python3
"""Reusable Blender 5.2+ headless scene kit for Audio-First technical explainer videos.

Designed to be imported inside `blender -b --factory-startup --python <scene.py>`.
Provides:
- Cycles OptiX/CUDA GPU + AgX color management setup (with EEVEE option)
- Blender 5.2 Layered-Action safe F-curve easing helpers
- 5 high-craft visual style presets: `studio`, `clay`, `blueprint`,
  `drafting_ink`, `exploded_cutaway`
- Procedural stage cyclorama, paper grain shader, Grease Pencil Line Art
  technical ink overlay, exploded servo/gear/PCB/dashed-axis primitives, lighting
  rigs, DoF camera rig, beveled vectors, and `timeline.json` frame-sync helpers.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import bpy
from mathutils import Euler, Matrix, Vector


# ---------------------------------------------------------------------------
# Timeline & Blender 5.2 Animation Helpers
# ---------------------------------------------------------------------------

def load_timeline(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def scene_frames(timeline: dict[str, Any], scene_id: str) -> tuple[int, int]:
    """Return 1-based inclusive (start_frame, end_frame) for a named scene."""
    for sc in timeline.get("scenes", []):
        if sc.get("id") == scene_id:
            return int(sc["start_frame"]) + 1, int(sc["end_frame"]) + 1
    raise KeyError(f"Scene id '{scene_id}' not found in timeline.json")


def iter_action_fcurves(action: Any):
    """Yield all F-curves across Blender 5.x Layered Actions and legacy Actions."""
    if action is None:
        return
    if hasattr(action, "layers") and action.layers:
        for layer in action.layers:
            for strip in getattr(layer, "strips", []):
                for cb in getattr(strip, "channelbags", []):
                    for fc in getattr(cb, "fcurves", []):
                        yield fc
    elif hasattr(action, "fcurves"):
        for fc in action.fcurves:
            yield fc


def smooth_all_keyframes(interpolation: str = "BEZIER") -> None:
    """Apply smooth easing handles across all animated actions (Blender 5.2 safe)."""
    for act in bpy.data.actions:
        for fc in iter_action_fcurves(act):
            for kp in fc.keyframe_points:
                kp.interpolation = interpolation
                if interpolation == "BEZIER":
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"


def reset_scene() -> None:
    """Clear default Blender objects cleanly while keeping the active scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------------------
# Render Engine & Color Management Setup (Blender 5.2 LTS)
# ---------------------------------------------------------------------------

def setup_render(
    width: int = 1920,
    height: int = 1080,
    fps: int = 30,
    engine: str = "CYCLES",
    samples: int = 48,
    exposure: float = 0.0,
    transparent_bg: bool = False,
) -> None:
    scene = bpy.context.scene
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA" if transparent_bg else "RGB"
    scene.render.film_transparent = transparent_bg

    # Filmic AgX tone mapping
    try:
        scene.view_settings.view_transform = "AgX"
    except TypeError:
        pass
    scene.view_settings.exposure = exposure

    if engine == "CYCLES":
        scene.render.engine = "CYCLES"
        scene.render.use_persistent_data = True
        scene.cycles.samples = samples
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.02
        scene.cycles.max_bounces = 8
        scene.cycles.diffuse_bounces = 4
        scene.cycles.glossy_bounces = 4
        scene.cycles.transmission_bounces = 6
        scene.cycles.transparent_max_bounces = 6

        gpu_backend = _enable_best_cycles_gpu()
        if gpu_backend:
            scene.cycles.device = "GPU"
            scene.cycles.use_denoising = True
            scene.cycles.denoiser = "OPTIX" if gpu_backend == "OPTIX" else "OPENIMAGEDENOISE"
        else:
            scene.cycles.device = "CPU"
            scene.cycles.use_denoising = True
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
    else:
        scene.render.engine = "BLENDER_EEVEE"
        scene.eevee.taa_render_samples = max(16, samples)
        scene.eevee.use_shadows = True
        scene.eevee.use_raytracing = True


def _enable_best_cycles_gpu() -> str | None:
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
    except Exception:
        return None
    for backend in ("OPTIX", "CUDA", "HIP", "METAL"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            matched = [d for d in prefs.devices if d.type == backend]
            if matched:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                return backend
        except Exception:
            continue
    return None


# ---------------------------------------------------------------------------
# Shader / Material Builders (Blender 5.2 Principled BSDF)
# ---------------------------------------------------------------------------

def _rgba(hex_or_tuple: str | tuple[float, ...], alpha: float = 1.0) -> tuple[float, float, float, float]:
    if isinstance(hex_or_tuple, str):
        h = hex_or_tuple.lstrip("#")
        r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
        # sRGB -> linear approximation for faithful AgX color appearance
        def to_lin(c: float) -> float:
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        return (to_lin(r), to_lin(g), to_lin(b), alpha)
    if len(hex_or_tuple) == 3:
        return (hex_or_tuple[0], hex_or_tuple[1], hex_or_tuple[2], alpha)
    return tuple(hex_or_tuple[:4])  # type: ignore[return-value]


def make_pbr_material(
    name: str,
    color: str | tuple[float, ...],
    metallic: float = 0.0,
    roughness: float = 0.4,
    coat: float = 0.0,
    subsurface: float = 0.0,
    transmission: float = 0.0,
    ior: float = 1.45,
    alpha: float = 1.0,
    emission_color: str | tuple[float, ...] | None = None,
    emission_strength: float = 0.0,
) -> Any:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = _rgba(color)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Subsurface Weight"].default_value = subsurface
    if subsurface > 0:
        bsdf.inputs["Subsurface Scale"].default_value = 0.03
    bsdf.inputs["Transmission Weight"].default_value = transmission
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Alpha"].default_value = alpha
    if emission_color is not None and emission_strength > 0:
        bsdf.inputs["Emission Color"].default_value = _rgba(emission_color)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_paper_material(
    name: str,
    base_color: str = "#f3ede0",
    grain_color: str = "#e4dccb",
    noise_scale: float = 36.0,
    bump_strength: float = 0.08,
) -> Any:
    """Procedural warm archival drafting paper shader with subtle fiber color + tooth bump."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.94
    bsdf.inputs["Specular IOR Level"].default_value = 0.06

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.32
    ramp.color_ramp.elements[0].color = _rgba(grain_color)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = _rgba(base_color)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.002

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_fresnel_xray_material(
    name: str,
    edge_color: str = "#38bdf8",
    core_color: str = "#0b2447",
    edge_strength: float = 4.2,
    core_alpha: float = 0.04,
    edge_power: float = 2.4,
) -> Any:
    """Crystal-clear center + sharp glowing rim hologram/X-Ray shader."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    emiss = nt.nodes.new("ShaderNodeEmission")
    emiss.inputs["Color"].default_value = _rgba(edge_color)
    emiss.inputs["Strength"].default_value = edge_strength

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5

    math_pow = nt.nodes.new("ShaderNodeMath")
    math_pow.operation = "POWER"
    math_pow.inputs[1].default_value = edge_power

    math_add = nt.nodes.new("ShaderNodeMath")
    math_add.operation = "ADD"
    math_add.use_clamp = True
    math_add.inputs[1].default_value = core_alpha

    nt.links.new(lw.outputs["Facing"], math_pow.inputs[0])
    nt.links.new(math_pow.outputs["Value"], math_add.inputs[0])
    nt.links.new(math_add.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(emiss.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Five Visual Style Presets:
#   studio | clay | blueprint | drafting_ink | exploded_cutaway
# ---------------------------------------------------------------------------

def apply_style_preset(style: str = "studio") -> dict[str, Any]:
    """Build world shader, studio cyclorama / grid floor, lighting rig, and return material palette."""
    style = style.lower().strip()
    valid = ("studio", "clay", "blueprint", "drafting_ink", "exploded_cutaway")
    if style not in valid:
        raise ValueError(f"Unknown style '{style}'. Choose from: {', '.join(valid)}")

    scene = bpy.context.scene
    world = bpy.data.worlds.new(name=f"World_{style}")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")

    if style == "studio":
        bg.inputs["Color"].default_value = _rgba("#0b0f17")
        bg.inputs["Strength"].default_value = 0.35
        floor_mat = make_pbr_material("StageFloor", "#111622", metallic=0.12, roughness=0.26, coat=0.25)
        _build_cyclorama(floor_mat, radius=16.0)
        _add_subtle_grid(color="#2a3c59", emission=1.1, extent=5.0, step=0.5, z=0.002)

        _add_area_light("KeyLight", (3.8, -3.5, 4.4), (0.0, 0.0, 0.9), energy=420, size=3.2, color="#fff4e6")
        _add_area_light("RimLight", (-3.8, 3.2, 3.6), (0.0, 0.0, 1.0), energy=340, size=2.6, color="#67d5ff")
        _add_area_light("FillLight", (-4.2, -2.0, 2.2), (0.0, 0.0, 0.8), energy=110, size=4.5, color="#b8d4ff")

        return {
            "base": make_pbr_material("MetalBase", "#1e2430", metallic=0.82, roughness=0.32),
            "link_primary": make_pbr_material("TitaniumLink", "#cfd6e0", metallic=0.92, roughness=0.22, coat=0.15),
            "link_dark": make_pbr_material("CarbonJoint", "#202632", metallic=0.35, roughness=0.42),
            "accent": make_pbr_material("CopperAccent", "#f59e0b", metallic=0.85, roughness=0.24),
            "glow_cyan": make_pbr_material("GlowCyan", "#38bdf8", emission_color="#38bdf8", emission_strength=6.0),
            "glow_coral": make_pbr_material("GlowCoral", "#fb7185", emission_color="#fb7185", emission_strength=5.5),
            "glow_green": make_pbr_material("GlowGreen", "#34d399", emission_color="#34d399", emission_strength=5.0),
            "ellipsoid": make_fresnel_xray_material("EllipsoidGlass", "#38bdf8", "#0c2d48", edge_strength=4.5, core_alpha=0.05, edge_power=2.2),
            "trajectory": make_pbr_material("TrajGlow", "#fbbf24", emission_color="#fbbf24", emission_strength=5.0),
        }

    if style == "clay":
        bg.inputs["Color"].default_value = _rgba("#f2eadf")
        bg.inputs["Strength"].default_value = 0.85
        floor_mat = make_pbr_material("ClayBackdrop", "#ece2d3", metallic=0.0, roughness=0.82, subsurface=0.05)
        _build_cyclorama(floor_mat, radius=16.0)
        _add_subtle_grid(color="#c7bba8", emission=0.0, extent=4.5, step=0.5, z=0.002)

        _add_area_light("ClayKey", (4.2, -3.6, 5.2), (0.0, 0.0, 0.8), energy=520, size=4.6, color="#fff7eb")
        _add_area_light("ClayFill", (-4.4, -2.4, 3.0), (0.0, 0.0, 0.9), energy=190, size=5.5, color="#dceeff")
        _add_area_light("ClayRim", (-2.2, 4.4, 3.8), (0.0, 0.0, 1.0), energy=220, size=3.4, color="#ffe8cc")

        return {
            "base": make_pbr_material("ClayCharcoal", "#3e444f", roughness=0.68, subsurface=0.12),
            "link_primary": make_pbr_material("ClayIvory", "#f7f2e8", roughness=0.62, subsurface=0.22),
            "link_dark": make_pbr_material("ClaySlate", "#546170", roughness=0.65, subsurface=0.14),
            "accent": make_pbr_material("ClayTerracotta", "#dc6843", roughness=0.58, subsurface=0.20),
            "glow_cyan": make_pbr_material("ClayTeal", "#2a9d8f", roughness=0.42, emission_color="#2a9d8f", emission_strength=1.4),
            "glow_coral": make_pbr_material("ClayCoral", "#e76f51", roughness=0.42, emission_color="#e76f51", emission_strength=1.6),
            "glow_green": make_pbr_material("ClaySage", "#52b788", roughness=0.45, emission_color="#52b788", emission_strength=1.2),
            "ellipsoid": make_pbr_material(
                "ClayTranslucentTeal", "#38a3a5", roughness=0.24, transmission=0.62, ior=1.36, subsurface=0.25,
                emission_color="#38a3a5", emission_strength=0.45,
            ),
            "trajectory": make_pbr_material("ClayGold", "#e9a825", roughness=0.40, emission_color="#e9a825", emission_strength=1.2),
        }

    if style == "drafting_ink":
        bg.inputs["Color"].default_value = _rgba("#f4efe4")
        bg.inputs["Strength"].default_value = 0.95
        paper_mat = make_paper_material("DraftingPaperStage", "#f5f0e4", "#e7dfd0", noise_scale=28.0, bump_strength=0.06)
        _build_cyclorama(paper_mat, radius=16.0)
        _add_subtle_grid(color="#c2b8a3", emission=0.0, extent=5.0, step=0.5, z=0.002, radius=0.0025)

        _add_area_light("DraftKey", (4.5, -3.5, 6.0), (0.0, 0.0, 0.8), energy=480, size=5.5, color="#fffbf2")
        _add_area_light("DraftFill", (-4.8, -2.5, 4.0), (0.0, 0.0, 0.8), energy=260, size=6.0, color="#eef5ff")

        return {
            "base": make_pbr_material("InkBasePaper", "#cfd6de", roughness=0.92),
            "link_primary": make_paper_material("InkIvoryWash", "#faf6ec", "#ebe3d3", noise_scale=60.0, bump_strength=0.04),
            "link_dark": make_pbr_material("InkSlateWash", "#8c99a8", roughness=0.90),
            "accent": make_pbr_material("InkVermilion", "#d65a3c", roughness=0.84),
            "glow_cyan": make_pbr_material("InkPrussian", "#2b6cb0", roughness=0.82),
            "glow_coral": make_pbr_material("InkRedMarker", "#d64545", roughness=0.80),
            "glow_green": make_pbr_material("InkTealMarker", "#2f855a", roughness=0.82),
            "ellipsoid": make_pbr_material(
                "InkVellumBlue", "#3b82b6", roughness=0.35, transmission=0.72, ior=1.08, alpha=0.65,
                emission_color="#2b6cb0", emission_strength=0.25,
            ),
            "trajectory": make_pbr_material("InkOchreLine", "#c78524", roughness=0.80),
            "ink_color": "#16202e",
        }

    if style == "exploded_cutaway":
        bg.inputs["Color"].default_value = _rgba("#eef3f8")
        bg.inputs["Strength"].default_value = 0.82
        floor_mat = make_pbr_material("LabFloor", "#e4ebf3", metallic=0.04, roughness=0.36, coat=0.12)
        _build_cyclorama(floor_mat, radius=16.0)
        _add_subtle_grid(color="#b8c7d9", emission=0.0, extent=5.5, step=0.5, z=0.002, radius=0.003)

        # Clean Branch Education high-readability 3-point clinical softbox lighting
        _add_area_light("LabKey", (3.8, -4.0, 5.0), (0.5, 0.0, 0.7), energy=560, size=4.2, color="#ffffff")
        _add_area_light("LabFill", (-4.4, -2.2, 3.2), (0.5, 0.0, 0.7), energy=260, size=5.0, color="#e0f2fe")
        _add_area_light("LabRim", (-1.5, 4.2, 3.8), (0.5, 0.0, 0.8), energy=300, size=3.4, color="#fff7ed")

        return {
            "base": make_pbr_material("CutawayBase", "#333c48", metallic=0.35, roughness=0.42),
            "link_primary": make_pbr_material("CutawayShellMatte", "#e5eaf0", metallic=0.08, roughness=0.34, coat=0.18),
            "link_dark": make_pbr_material("CutawayCoreDark", "#262e3a", metallic=0.62, roughness=0.34),
            "casing_ghost": make_pbr_material(
                "CutawayGhostAcrylic", "#dbeafe", metallic=0.0, roughness=0.14,
                transmission=0.78, ior=1.46, coat=0.35,
            ),
            "copper": make_pbr_material("ServoCopper", "#d4733b", metallic=0.96, roughness=0.22),
            "steel": make_pbr_material("MachinedSteel", "#c7d1dc", metallic=0.95, roughness=0.20, coat=0.10),
            "pcb_green": make_pbr_material("DriverPCB", "#0f6e43", metallic=0.05, roughness=0.32, coat=0.38),
            "ic_black": make_pbr_material("ICPackage", "#181c22", metallic=0.08, roughness=0.45),
            "gold": make_pbr_material("GoldPads", "#eab308", metallic=0.96, roughness=0.18),
            "accent": make_pbr_material("SignalOrange", "#f97316", metallic=0.18, roughness=0.30, coat=0.25),
            "glow_cyan": make_pbr_material("DataBusCyan", "#06b6d4", roughness=0.25, emission_color="#06b6d4", emission_strength=3.2),
            "glow_coral": make_pbr_material("TorqueCoral", "#ef4444", roughness=0.30, emission_color="#ef4444", emission_strength=2.2),
            "glow_green": make_pbr_material("SignalEmerald", "#10b981", roughness=0.30, emission_color="#10b981", emission_strength=2.0),
            "ellipsoid": make_pbr_material(
                "CutawayEllipsoid", "#0ea5e9", roughness=0.18, transmission=0.76, ior=1.35,
                emission_color="#0ea5e9", emission_strength=0.45,
            ),
            "trajectory": make_pbr_material("ExplodedGuide", "#f59e0b", roughness=0.30, emission_color="#f59e0b", emission_strength=1.8),
            "guide_axis": make_pbr_material("DashedAxisMat", "#475569", roughness=0.55),
        }

    # blueprint (Engineering X-Ray / CAD Blueprint)
    bg.inputs["Color"].default_value = _rgba("#061326")
    bg.inputs["Strength"].default_value = 0.28
    floor_mat = make_pbr_material("BlueprintFloor", "#081a33", metallic=0.05, roughness=0.42)
    _build_cyclorama(floor_mat, radius=16.0)
    _add_subtle_grid(color="#1d6fa5", emission=2.4, extent=5.5, step=0.5, z=0.002)

    _add_area_light("BlueKey", (3.6, -3.6, 4.6), (0.0, 0.0, 0.9), energy=260, size=3.4, color="#bae6fd")
    _add_area_light("BlueRim", (-3.8, 3.6, 3.4), (0.0, 0.0, 1.0), energy=320, size=2.8, color="#38bdf8")

    return {
        "base": make_fresnel_xray_material("BpBase", "#38bdf8", "#071d38", edge_strength=3.6, core_alpha=0.14, edge_power=2.0),
        "link_primary": make_fresnel_xray_material("BpShell", "#7dd3fc", "#0c2e59", edge_strength=4.5, core_alpha=0.08, edge_power=2.1),
        "link_dark": make_pbr_material("BpCore", "#0e3a66", metallic=0.4, roughness=0.35, emission_color="#0ea5e9", emission_strength=0.6),
        "accent": make_pbr_material("BpOrange", "#fb923c", emission_color="#fb923c", emission_strength=4.5),
        "glow_cyan": make_pbr_material("BpCyan", "#38bdf8", emission_color="#38bdf8", emission_strength=6.5),
        "glow_coral": make_pbr_material("BpCoral", "#f43f5e", emission_color="#f43f5e", emission_strength=6.0),
        "glow_green": make_pbr_material("BpGreen", "#4ade80", emission_color="#4ade80", emission_strength=5.5),
        "ellipsoid": make_fresnel_xray_material("BpEllipsoid", "#fb923c", "#431407", edge_strength=5.0, core_alpha=0.05, edge_power=2.2),
        "trajectory": make_pbr_material("BpTraj", "#fde047", emission_color="#fde047", emission_strength=6.0),
    }


def _build_cyclorama(material: Any, radius: float = 16.0) -> Any:
    """Create a seamless curved studio backdrop (L-sweep)."""
    mesh = bpy.data.meshes.new("CycloramaMesh")
    obj = bpy.data.objects.new("Cyclorama", mesh)
    bpy.context.collection.objects.link(obj)

    w = radius
    verts = []
    faces = []
    # Flat floor from y=-w to y=3.5, then smooth quarter-circle curve up to z=10
    profile: list[tuple[float, float]] = [(-w, 0.0), (2.2, 0.0)]
    curve_r = 3.6
    cy, cz = 2.2, curve_r
    steps = 16
    for i in range(1, steps + 1):
        ang = -math.pi / 2 + (math.pi / 2) * (i / steps)
        profile.append((cy + curve_r * math.cos(ang), cz + curve_r * math.sin(ang)))
    profile.append((cy + curve_r, cz + 8.0))

    for y, z in profile:
        verts.append((-w, y, z))
        verts.append((w, y, z))
    for i in range(len(profile) - 1):
        a, b = 2 * i, 2 * i + 1
        c, d = 2 * (i + 1) + 1, 2 * (i + 1)
        faces.append((a, b, c, d))

    mesh.from_pydata(verts, [], faces)
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.update()
    obj.data.materials.append(material)
    return obj


def _add_subtle_grid(
    color: str,
    emission: float,
    extent: float = 5.0,
    step: float = 0.5,
    z: float = 0.002,
    radius: float = 0.0045,
) -> Any:
    curve = bpy.data.curves.new("FloorGridCurve", type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 1

    n = int(round(extent / step))
    for i in range(-n, n + 1):
        pos = i * step
        for p0, p1 in (((-extent, pos, z), (extent, pos, z)), ((pos, -extent, z), (pos, extent, z))):
            sp = curve.splines.new("POLY")
            sp.points.add(1)
            sp.points[0].co = (*p0, 1.0)
            sp.points[1].co = (*p1, 1.0)

    obj = bpy.data.objects.new("FloorGrid", curve)
    bpy.context.collection.objects.link(obj)
    mat = make_pbr_material(
        "FloorGridMat", color, roughness=0.5,
        emission_color=color if emission > 0 else None, emission_strength=emission,
    )
    obj.data.materials.append(mat)
    return obj


def _add_area_light(
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    energy: float,
    size: float,
    color: str = "#ffffff",
) -> Any:
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.energy = energy
    ldata.size = size
    ldata.shape = "RECTANGLE"
    ldata.size_y = size * 0.72
    ldata.color = _rgba(color)[:3]
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    bpy.context.collection.objects.link(lobj)
    lobj.location = Vector(location)
    direction = Vector(target) - lobj.location
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lobj


# ---------------------------------------------------------------------------
# Camera Rig & Geometry Primitives
# ---------------------------------------------------------------------------

def add_camera_rig(
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    lens_mm: float = 50.0,
    dof_fstop: float | None = 4.0,
) -> tuple[Any, Any]:
    """Create a Camera tracked cleanly to a Target Empty with optional autofocus DoF."""
    empty = bpy.data.objects.new("CameraTarget", None)
    empty.location = Vector(target)
    bpy.context.collection.objects.link(empty)

    cdata = bpy.data.cameras.new("MainCamera")
    cdata.lens = lens_mm
    cdata.clip_start = 0.05
    cdata.clip_end = 100.0
    if dof_fstop is not None:
        cdata.dof.use_dof = True
        cdata.dof.focus_object = empty
        cdata.dof.aperture_fstop = dof_fstop

    cam = bpy.data.objects.new("MainCamera", cdata)
    cam.location = Vector(location)
    bpy.context.collection.objects.link(cam)

    track = cam.constraints.new(type="TRACK_TO")
    track.target = empty
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    bpy.context.scene.camera = cam
    return cam, empty


def set_smooth_bevel(obj: Any, width: float = 0.012, segments: int = 3) -> None:
    if width > 0:
        bev = obj.modifiers.new(name="Bevel", type="BEVEL")
        bev.width = width
        bev.segments = segments
        bev.limit_method = "ANGLE"
    for poly in obj.data.polygons:
        poly.use_smooth = True


def add_cylinder(
    name: str,
    radius: float,
    depth: float,
    location: tuple[float, float, float] = (0, 0, 0),
    rotation: tuple[float, float, float] = (0, 0, 0),
    material: Any = None,
    bevel: float = 0.008,
    parent: Any = None,
    vertices: int = 48,
) -> Any:
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    set_smooth_bevel(obj, width=bevel)
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


def add_torus_ring(
    name: str,
    major_radius: float,
    minor_radius: float = 0.012,
    location: tuple[float, float, float] = (0, 0, 0),
    rotation: tuple[float, float, float] = (0, 0, 0),
    material: Any = None,
    parent: Any = None,
) -> Any:
    bpy.ops.mesh.primitive_torus_add(
        major_segments=48, minor_segments=20,
        major_radius=major_radius, minor_radius=minor_radius,
        location=location, rotation=rotation,
    )
    obj = bpy.context.active_object
    obj.name = name
    set_smooth_bevel(obj, width=0.0)
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


def add_box(
    name: str,
    size_xyz: tuple[float, float, float],
    location: tuple[float, float, float] = (0, 0, 0),
    material: Any = None,
    bevel: float = 0.012,
    parent: Any = None,
) -> Any:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = Vector(size_xyz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    set_smooth_bevel(obj, width=bevel)
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


def add_vector_arrow(
    name: str,
    length: float = 0.55,
    shaft_r: float = 0.016,
    head_r: float = 0.042,
    head_len: float = 0.12,
    material: Any = None,
    parent: Any = None,
) -> Any:
    """Create a +Z-aligned 3D arrow rooted at its origin so scaling/rotating is trivial."""
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    shaft_len = max(0.05, length - head_len)
    add_cylinder(
        f"{name}_shaft", shaft_r, shaft_len, location=(0, 0, shaft_len / 2.0),
        material=material, bevel=0.003, parent=root, vertices=24,
    )
    bpy.ops.mesh.primitive_cone_add(
        vertices=28, radius1=head_r, radius2=0.0, depth=head_len,
        location=(0, 0, shaft_len + head_len / 2.0),
    )
    head = bpy.context.active_object
    head.name = f"{name}_head"
    set_smooth_bevel(head, width=0.0)
    if material:
        head.data.materials.append(material)
    head.parent = root
    return root


def add_curve_ribbon(
    name: str,
    points: list[tuple[float, float, float]],
    radius: float = 0.012,
    material: Any = None,
) -> Any:
    curve = bpy.data.curves.new(f"{name}Curve", type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 4
    sp = curve.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for idx, pt in enumerate(points):
        sp.points[idx].co = (*pt, 1.0)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    return obj


# ---------------------------------------------------------------------------
# Technical Drafting Line Art & Exploded-Cutaway Primitives (Blender 5.2+)
# ---------------------------------------------------------------------------

def get_or_create_collection(name: str) -> Any:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def move_objects_to_collection(objects: list[Any], collection: Any) -> None:
    for obj in objects:
        for col in list(obj.users_collection):
            col.objects.unlink(obj)
        collection.objects.link(obj)


def add_line_art_overlay(
    name: str = "TechnicalLineArt",
    source_collection: Any = None,
    ink_color: str = "#16202e",
    radius: float = 0.0055,
    crease_deg: float = 138.0,
) -> Any:
    """Add Blender 5.2 Grease Pencil v3 Line Art modifier tracing silhouettes, creases & intersections."""
    bpy.ops.object.grease_pencil_add(type="EMPTY")
    gp = bpy.context.active_object
    gp.name = name

    layer = gp.data.layers.new("InkLines", set_active=True)
    layer.frames.new(1)

    mat = bpy.data.materials.new(f"{name}_Mat")
    bpy.data.materials.create_gpencil_data(mat)
    mat.grease_pencil.color = _rgba(ink_color)
    gp.data.materials.append(mat)

    mod = gp.modifiers.new("LineArt", type="LINEART")
    if source_collection is not None:
        mod.source_type = "COLLECTION"
        mod.source_collection = source_collection
    else:
        mod.source_type = "SCENE"
    mod.target_layer = "InkLines"
    mod.target_material = mat
    mod.radius = radius
    mod.use_contour = True
    mod.use_crease = True
    mod.crease_threshold = math.radians(crease_deg)
    mod.use_intersection = True
    mod.use_material = True
    return gp


def add_dashed_axis(
    name: str,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    dash_len: float = 0.032,
    gap_len: float = 0.022,
    radius: float = 0.004,
    material: Any = None,
    parent: Any = None,
) -> Any:
    """Create a crisp 3D dashed alignment line between p0 and p1 for exploded assemblies."""
    v0, v1 = Vector(p0), Vector(p1)
    diff = v1 - v0
    total = diff.length
    if total < 1e-4:
        return None
    u = diff / total

    curve = bpy.data.curves.new(f"{name}Curve", type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 2

    t = 0.0
    while t < total:
        t_end = min(total, t + dash_len)
        sp = curve.splines.new("POLY")
        sp.points.add(1)
        a = v0 + u * t
        b = v0 + u * t_end
        sp.points[0].co = (a.x, a.y, a.z, 1.0)
        sp.points[1].co = (b.x, b.y, b.z, 1.0)
        t += dash_len + gap_len

    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


def add_gear_ring(
    name: str,
    outer_r: float = 0.11,
    inner_r: float = 0.072,
    thickness: float = 0.032,
    teeth: int = 24,
    tooth_depth: float = 0.014,
    location: tuple[float, float, float] = (0, 0, 0),
    rotation: tuple[float, float, float] = (0, 0, 0),
    material: Any = None,
    parent: Any = None,
) -> Any:
    """Procedural extruded precision spur/harmonic gear ring mesh."""
    mesh = bpy.data.meshes.new(f"{name}Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    n = teeth * 4
    hz = thickness * 0.5
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int, int]] = []

    for i in range(n):
        ang = 2.0 * math.pi * i / n
        phase = i % 4
        r_out = outer_r + tooth_depth if phase in (1, 2) else outer_r
        c, s = math.cos(ang), math.sin(ang)
        # 4 verts per angular slice: outer_bot, outer_top, inner_top, inner_bot
        verts.append((r_out * c, r_out * s, -hz))
        verts.append((r_out * c, r_out * s, hz))
        verts.append((inner_r * c, inner_r * s, hz))
        verts.append((inner_r * c, inner_r * s, -hz))

    for i in range(n):
        j = (i + 1) % n
        b0, b1 = 4 * i, 4 * j
        faces.append((b0 + 0, b1 + 0, b1 + 1, b0 + 1))  # outer rim
        faces.append((b0 + 1, b1 + 1, b1 + 2, b0 + 2))  # top ring
        faces.append((b0 + 2, b1 + 2, b1 + 3, b0 + 3))  # inner bore
        faces.append((b0 + 3, b1 + 3, b1 + 0, b0 + 0))  # bottom ring

    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    set_smooth_bevel(obj, width=0.0018, segments=2)
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


def add_half_shell_cylinder(
    name: str,
    outer_r: float = 0.145,
    inner_r: float = 0.128,
    depth: float = 0.14,
    span_deg: float = 215.0,
    start_deg: float = 20.0,
    segments: int = 36,
    location: tuple[float, float, float] = (0, 0, 0),
    rotation: tuple[float, float, float] = (0, 0, 0),
    material: Any = None,
    parent: Any = None,
) -> Any:
    """Clean architectural cutaway cylindrical shell (open wedge exposes interior)."""
    mesh = bpy.data.meshes.new(f"{name}Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    hz = depth * 0.5
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int, int]] = []
    a0 = math.radians(start_deg)
    da = math.radians(span_deg) / segments

    for i in range(segments + 1):
        ang = a0 + i * da
        c, s = math.cos(ang), math.sin(ang)
        verts.append((outer_r * c, outer_r * s, -hz))
        verts.append((outer_r * c, outer_r * s, hz))
        verts.append((inner_r * c, inner_r * s, hz))
        verts.append((inner_r * c, inner_r * s, -hz))

    for i in range(segments):
        b0, b1 = 4 * i, 4 * (i + 1)
        faces.append((b0 + 0, b1 + 0, b1 + 1, b0 + 1))
        faces.append((b0 + 1, b1 + 1, b1 + 2, b0 + 2))
        faces.append((b0 + 2, b1 + 2, b1 + 3, b0 + 3))
        faces.append((b0 + 3, b1 + 3, b1 + 0, b0 + 0))

    # End cut faces showing real wall thickness
    faces.append((0, 1, 2, 3))
    e = 4 * segments
    faces.append((e + 0, e + 3, e + 2, e + 1))

    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    set_smooth_bevel(obj, width=0.003, segments=2)
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj
