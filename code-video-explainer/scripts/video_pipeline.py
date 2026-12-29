#!/usr/bin/env python3
"""Audio-First timeline builder and keyframe contact-sheet tool for code-video-explainer.

Pure Python 3.10+ stdlib (invokes edge-tts / ffmpeg / ffprobe when building media).
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

STARTER_STORYBOARD = {
    "title": "Technical Explainer Demo",
    "fps": 30,
    "voice": "zh-CN-YunxiNeural",
    "scenes": [
        {
            "id": "scene_01_hook",
            "title": "核心直觉与问题定义",
            "narration": "在机器人运动学中，雅可比矩阵把关节速度精确映射到末端执行器的空间速度。",
            "visual_notes": "Show 3D manipulator arm with end-effector velocity vector and KaTeX J(q) equation.",
            "pad_after_s": 0.4,
        },
        {
            "id": "scene_02_geometry",
            "title": "可操作度椭圆与奇异点",
            "narration": "当椭球在某个方向被压扁成一条直线时，机械臂就进入了奇异位形，失去该方向的瞬时运动能力。",
            "visual_notes": "Animate joint elbow approaching full extension while manipulability ellipsoid collapses.",
            "pad_after_s": 0.5,
        },
    ],
}


def format_srt_ts(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000.0)))
    hours, rem = divmod(ms_total, 3600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def build_timeline_entries(scenes: list[dict[str, Any]], durations_s: list[float], fps: int) -> list[dict[str, Any]]:
    if len(scenes) != len(durations_s):
        raise ValueError("scenes and durations_s length mismatch")
    entries: list[dict[str, Any]] = []
    cursor_s = 0.0
    for idx, (sc, audio_dur) in enumerate(zip(scenes, durations_s), 1):
        pad_s = float(sc.get("pad_after_s", 0.35))
        total_dur = round(audio_dur + pad_s, 3)
        start_s = round(cursor_s, 3)
        end_s = round(cursor_s + total_dur, 3)
        start_frame = int(round(start_s * fps))
        end_frame = int(round(end_s * fps))
        entries.append({
            "index": idx,
            "id": sc.get("id", f"scene_{idx:02d}"),
            "title": sc.get("title", ""),
            "narration": sc.get("narration", ""),
            "audio_duration_s": round(audio_dur, 3),
            "pad_after_s": round(pad_s, 3),
            "duration_s": total_dur,
            "start_s": start_s,
            "end_s": end_s,
            "start_frame": start_frame,
            "end_frame": max(start_frame + 1, end_frame),
            "duration_frames": max(1, end_frame - start_frame),
        })
        cursor_s = end_s
    return entries


def split_narration_clauses(text: str, min_chars: int = 7) -> list[str]:
    """Split a long Chinese/English narration sentence into clean short subtitle beats."""
    clean_text = text.strip()
    if len(clean_text) <= 22:
        return [clean_text.rstrip("，；：。")]
    raw_parts = [p.strip() for p in re.split(r"(?<=[，；：。！？])", clean_text) if p.strip()]
    parts: list[str] = []
    for p in raw_parts:
        if parts and len(p) < min_chars:
            parts[-1] += p
        else:
            parts.append(p)
    return [p.rstrip("，；：。") for p in parts if p.rstrip("，；：。")]


def render_srt(entries: list[dict[str, Any]], split_clauses: bool = True) -> str:
    blocks = []
    cue_idx = 1
    for e in entries:
        speak_start = float(e["start_s"])
        speak_dur = min(float(e["duration_s"]), float(e["audio_duration_s"]))
        clauses = split_narration_clauses(str(e["narration"])) if split_clauses else [str(e["narration"]).strip()]
        total_chars = sum(len(c) for c in clauses) or 1
        cur = speak_start
        for clause in clauses:
            seg_d = speak_dur * (len(clause) / total_chars)
            blocks.append(
                f"{cue_idx}\n"
                f"{format_srt_ts(cur)} --> {format_srt_ts(cur + seg_d)}\n"
                f"{clause}\n"
            )
            cur += seg_d
            cue_idx += 1
    return "\n".join(blocks)


def probe_duration_s(media_path: Path) -> float:
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(res.stdout.strip())


def cmd_init_script(out_path: Path) -> int:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(STARTER_STORYBOARD, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote starter storyboard: {out_path}")
    return 0


def resolve_edge_tts_cmd() -> list[str] | None:
    if shutil.which("edge-tts"):
        return ["edge-tts"]
    if shutil.which("uvx"):
        return ["uvx", "edge-tts"]
    return None


def cmd_build_audio(storyboard_path: Path, out_dir: Path, voice: str | None, rate: str, fps_override: int | None) -> int:
    tts_cmd = resolve_edge_tts_cmd()
    if not tts_cmd:
        print("Missing 'edge-tts' (and 'uvx' fallback not found). Install via `uv tool install edge-tts`.", file=sys.stderr)
        return 2
    for bin_name in ("ffmpeg", "ffprobe"):
        if not shutil.which(bin_name):
            print(f"Missing required tool '{bin_name}' in PATH.", file=sys.stderr)
            return 2

    sb = json.loads(storyboard_path.read_text(encoding="utf-8"))
    scenes = sb.get("scenes") or []
    if not scenes:
        print("Storyboard contains no scenes.", file=sys.stderr)
        return 2

    fps = int(fps_override or sb.get("fps", 30))
    use_voice = voice or sb.get("voice", "zh-CN-YunxiNeural")
    out_dir.mkdir(parents=True, exist_ok=True)

    durations: list[float] = []
    padded_files: list[Path] = []
    for idx, sc in enumerate(scenes, 1):
        text = str(sc.get("narration", "")).strip()
        if not text:
            raise ValueError(f"Scene #{idx} has empty narration")
        raw_mp3 = out_dir / f"seg_{idx:02d}_raw.mp3"
        pad_mp3 = out_dir / f"seg_{idx:02d}.mp3"
        subprocess.run(
            [*tts_cmd, "--voice", use_voice, f"--rate={rate}", "--text", text, "--write-media", str(raw_mp3)],
            check=True,
        )
        dur = probe_duration_s(raw_mp3)
        durations.append(dur)
        pad_s = float(sc.get("pad_after_s", 0.35))
        if pad_s > 0:
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-v",
                    "error",
                    "-i",
                    str(raw_mp3),
                    "-af",
                    f"apad=pad_dur={pad_s:.3f}",
                    "-c:a",
                    "libmp3lame",
                    "-q:a",
                    "2",
                    str(pad_mp3),
                ],
                check=True,
            )
            raw_mp3.unlink(missing_ok=True)
        else:
            raw_mp3.replace(pad_mp3)
        padded_files.append(pad_mp3)

    entries = build_timeline_entries(scenes, durations, fps)
    for e, pf in zip(entries, padded_files):
        e["audio_file"] = pf.name

    concat_list = out_dir / "_concat.txt"
    concat_list.write_text(
        "".join(f"file '{pf.resolve()}'\n" for pf in padded_files),
        encoding="utf-8",
    )
    master_mp3 = out_dir / "narration_full.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(master_mp3)],
        check=True,
    )
    concat_list.unlink(missing_ok=True)

    timeline = {
        "title": sb.get("title", ""),
        "fps": fps,
        "voice": use_voice,
        "total_duration_s": entries[-1]["end_s"] if entries else 0.0,
        "total_frames": entries[-1]["end_frame"] if entries else 0,
        "master_audio": master_mp3.name,
        "scenes": entries,
    }
    (out_dir / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "subtitles.srt").write_text(render_srt(entries), encoding="utf-8")
    print(json.dumps({"status": "ok", "scenes": len(entries), "total_duration_s": timeline["total_duration_s"], "out_dir": str(out_dir)}, ensure_ascii=False))
    return 0


def cmd_mux(
    video: Path,
    audio: Path,
    out_mp4: Path,
    overlay: Path | None = None,
    subtitles: Path | None = None,
    fps: int | None = None,
) -> int:
    if not shutil.which("ffmpeg"):
        print("Missing required tool 'ffmpeg' in PATH.", file=sys.stderr)
        return 2
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-v", "error"]
    if video.is_dir():
        # Frame sequence directory (frame_0001.png or %04d.png)
        if fps:
            cmd += ["-framerate", str(fps)]
        pattern = video / "%04d.png"
        if not (video / "0001.png").is_file():
            pngs = sorted(video.glob("*.png"))
            if not pngs:
                print(f"No PNG frames found in {video}", file=sys.stderr)
                return 2
            prefix = re.sub(r"\d+\.png$", "", pngs[0].name)
            digits = len(pngs[0].stem) - len(prefix)
            pattern = video / f"{prefix}%0{digits}d.png"
        cmd += ["-i", str(pattern)]
    else:
        cmd += ["-i", str(video)]

    audio_idx = 1
    if overlay:
        cmd += ["-i", str(overlay)]
        audio_idx = 2
    cmd += ["-i", str(audio)]

    vf_parts = []
    if overlay and subtitles:
        esc_srt = str(subtitles.resolve()).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
        cmd += [
            "-filter_complex",
            f"[0:v][1:v]overlay=0:0:shortest=1,subtitles='{esc_srt}':force_style='FontSize=20,MarginV=26,Outline=1.5'[vout]",
            "-map", "[vout]", "-map", f"{audio_idx}:a",
        ]
    elif overlay:
        cmd += ["-filter_complex", "[0:v][1:v]overlay=0:0:shortest=1[vout]", "-map", "[vout]", "-map", f"{audio_idx}:a"]
    elif subtitles:
        esc_srt = str(subtitles.resolve()).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
        vf_parts.append(f"subtitles='{esc_srt}':force_style='FontSize=20,MarginV=26,Outline=1.5'")
        cmd += ["-vf", ",".join(vf_parts), "-map", "0:v", "-map", f"{audio_idx}:a"]
    else:
        cmd += ["-map", "0:v", "-map", f"{audio_idx}:a"]

    cmd += [
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-shortest", str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    print(json.dumps({"status": "ok", "out_mp4": str(out_mp4)}))
    return 0


def cmd_contact_sheet(inp: Path, out_png: Path, samples: int, width: int) -> int:
    for bin_name in ("ffmpeg", "ffprobe"):
        if not shutil.which(bin_name):
            print(f"Missing required tool '{bin_name}' in PATH.", file=sys.stderr)
            return 2

    out_png.parent.mkdir(parents=True, exist_ok=True)
    dur = probe_duration_s(inp)
    n = max(1, samples)
    cols = 2 if n > 1 else 1
    rows = math.ceil(n / cols)
    step = dur / (n + 1)
    fps_filter = f"fps=1/{max(step, 0.2):.4f}"
    vf = f"select='not(mod(n,1))',{fps_filter},scale={width}:-1,tile={cols}x{rows}:margin=8:padding=8:color=black"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(inp), "-vf", vf, "-frames:v", "1", str(out_png)],
        check=True,
    )
    print(json.dumps({"status": "ok", "duration_s": round(dur, 2), "grid": f"{cols}x{rows}", "out_png": str(out_png)}))
    return 0


def run_self_test() -> int:
    assert format_srt_ts(0.0) == "00:00:00,000"
    assert format_srt_ts(65.432) == "00:01:05,432"
    entries = build_timeline_entries(STARTER_STORYBOARD["scenes"], [4.2, 5.1], fps=30)
    assert len(entries) == 2
    assert entries[0]["start_s"] == 0.0 and entries[0]["end_s"] == 4.6
    assert entries[1]["start_s"] == 4.6 and entries[1]["end_s"] == 10.2
    assert entries[1]["end_frame"] == 306
    srt_raw = render_srt(entries, split_clauses=False)
    assert "00:00:00,000 --> 00:00:04,200" in srt_raw
    assert "00:00:04,600 --> 00:00:09,700" in srt_raw
    srt_split = render_srt(entries, split_clauses=True)
    assert srt_split.count("-->") >= 4, srt_split
    print("code-video-explainer self-test: ALL 8 ASSERTIONS PASSED")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audio-First programmatic video pipeline helper")
    parser.add_argument("--self-test", action="store_true", help="Run offline unit tests")
    sub = parser.add_subparsers(dest="cmd")

    p_init = sub.add_parser("init-script", help="Write starter storyboard.json")
    p_init.add_argument("--out", type=Path, default=Path("storyboard.json"))

    p_aud = sub.add_parser("build-audio", help="Generate TTS segments, timeline.json, and SRT")
    p_aud.add_argument("storyboard", type=Path)
    p_aud.add_argument("--out", type=Path, default=Path("build/audio"))
    p_aud.add_argument("--voice", default=None)
    p_aud.add_argument("--rate", default="+0%")
    p_aud.add_argument("--fps", type=int, default=None)

    p_cs = sub.add_parser("contact-sheet", help="Extract keyframe contact sheet from a video render")
    p_cs.add_argument("--input", type=Path, required=True)
    p_cs.add_argument("--out", type=Path, default=Path("build/keyframes_check.png"))
    p_cs.add_argument("--samples", type=int, default=4)
    p_cs.add_argument("--width", type=int, default=640)

    p_mux = sub.add_parser("mux", help="Mux rendered frames/video + optional transparent overlay + audio + optional SRT")
    p_mux.add_argument("--video", type=Path, required=True, help="Input video file OR PNG frames directory")
    p_mux.add_argument("--audio", type=Path, required=True, help="Master narration audio file")
    p_mux.add_argument("--out", type=Path, required=True, help="Output MP4 path")
    p_mux.add_argument("--overlay", type=Path, default=None, help="Optional RGBA/transparent overlay video")
    p_mux.add_argument("--subtitles", type=Path, default=None, help="Optional SRT file to burn in")
    p_mux.add_argument("--fps", type=int, default=30, help="Frame rate when --video is a PNG directory")

    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if args.cmd == "init-script":
        return cmd_init_script(args.out)
    if args.cmd == "build-audio":
        return cmd_build_audio(args.storyboard, args.out, args.voice, args.rate, args.fps)
    if args.cmd == "contact-sheet":
        return cmd_contact_sheet(args.input, args.out, args.samples, args.width)
    if args.cmd == "mux":
        return cmd_mux(args.video, args.audio, args.out, args.overlay, args.subtitles, args.fps)

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
