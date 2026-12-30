#!/usr/bin/env python3
"""Taste Visual Studio CLI: scaffold, Taste/triad lint, Chrome dual-scale check, 2x export, and output routing.

Zero Node.js dependencies — runs on Python 3.10+ stdlib, optional Pillow (for contact-sheet
stitching, auto-trimming, and <300 KB compression), and local Chrome/Chromium.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html as html_lib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

SKILL_ROOT = Path(__file__).resolve().parent.parent
THEMES_DIR = SKILL_ROOT / "themes"
COMPONENTS_DIR = SKILL_ROOT / "components"
MANIFEST_PATH = THEMES_DIR / "manifest.json"
SECRETARY_CONFIG = Path.home() / ".config" / "daily-secretary" / "config.json"

EXTERNAL_URL_RE = re.compile(
    r"""(?:src|href)\s*=\s*["']https?://|@import\s+(?:url\()?\s*["']?https?://""",
    re.IGNORECASE,
)
STYLE_BLOCK_RE = re.compile(r"<style[^>]*>([\s\S]*?)</style>", re.IGNORECASE)
CSS_COMMENT_RE = re.compile(r"/\*[\s\S]*?\*/")
HEX_COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")
TRANSITION_ALL_RE = re.compile(r"\btransition\s*:\s*all\b|\btransition-all\b", re.IGNORECASE)
EYEBROW_NUM_RE = re.compile(
    r"<h[1-3][^>]*>\s*(?:\[\s*)?0[1-9]\s*(?:/|·|\.)\s*",
    re.IGNORECASE,
)
AI_BUZZWORD_RE = re.compile(
    r"\b(?:seamless(?:ly)?|unleash(?:ing)?|reimagined|next-gen|game-chang(?:er|ing))\b",
    re.IGNORECASE,
)
BOX_SHADOW_RE = re.compile(r"box-shadow\s*:\s*([^;{}]+)", re.IGNORECASE)
THEME_ATTR_RE = re.compile(r"""data-theme\s*=\s*["']([a-zA-Z0-9_-]+)["']""")


def load_manifest() -> dict[str, Any]:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def get_theme_entry(theme_id: str) -> dict[str, Any]:
    manifest = load_manifest()
    for t in manifest.get("themes", []):
        if t["id"] == theme_id:
            return t
    known = ", ".join(t["id"] for t in manifest.get("themes", []))
    raise SystemExit(f"Unknown theme '{theme_id}'. Available: {known}")


def find_chrome() -> str:
    env_bin = os.environ.get("CHROME")
    candidates = [
        env_bin,
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        shutil.which("microsoft-edge"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return c
    raise SystemExit(
        "Chrome/Chromium binary not found. Install Chrome or set CHROME=/path/to/chrome."
    )


def strip_css_comments(css: str) -> str:
    return CSS_COMMENT_RE.sub("", css)


def extract_css_text(doc: str) -> str:
    blocks = STYLE_BLOCK_RE.findall(doc)
    inline_styles = re.findall(r"""style\s*=\s*["']([^"']+)["']""", doc, re.IGNORECASE)
    return strip_css_comments("\n".join(blocks + inline_styles))


def parse_max_shadow_blur_px(css: str) -> int:
    """Return the maximum blur radius (in px) found across CSS box-shadow declarations."""
    max_blur = 0
    for match in BOX_SHADOW_RE.finditer(css):
        val = match.group(1).strip()
        if val.lower() in ("none", "inherit", "initial", "unset"):
            continue
        # Split comma-separated shadows safely outside rgb(...)
        parts = re.split(r",(?![^(]*\))", val)
        for part in parts:
            # Strip color functions so numbers inside rgba(...) don't pollute length parsing
            cleaned = re.sub(r"(?:rgba?|hsla?)\([^)]*\)", "", part)
            cleaned = re.sub(r"var\([^)]*\)", "", cleaned)
            cleaned = re.sub(r"\binset\b", "", cleaned, flags=re.IGNORECASE)
            lengths = re.findall(r"-?\d+(?:\.\d+)?(?:px)?\b", cleaned)
            # box-shadow lengths: offset-x, offset-y, [blur-radius], [spread-radius]
            if len(lengths) >= 3:
                blur_token = lengths[2]
                try:
                    blur_px = int(round(float(blur_token.replace("px", ""))))
                    if blur_px > max_blur:
                        max_blur = blur_px
                except ValueError:
                    pass
    return max_blur


def lint_html_content(doc: str, theme_override: str | None = None) -> dict[str, Any]:
    """Run Taste anti-slop + theme color/motion triad contract checks on HTML source."""
    errors: list[str] = []
    warnings: list[str] = []

    detected = THEME_ATTR_RE.search(doc)
    theme_id = theme_override or (detected.group(1) if detected else None)
    if not theme_id:
        errors.append("Missing data-theme=\"<theme_id>\" attribute on HTML/body container.")
        return {"ok": False, "theme": None, "errors": errors, "warnings": warnings}

    manifest = load_manifest()
    theme_map = {t["id"]: t for t in manifest.get("themes", [])}
    if theme_id not in theme_map:
        errors.append(f"Unregistered theme '{theme_id}' in data-theme attribute.")
        return {"ok": False, "theme": theme_id, "errors": errors, "warnings": warnings}

    theme_cfg = theme_map[theme_id]
    rules = theme_cfg.get("lint_rules", {})
    css = extract_css_text(doc)
    css_lower = css.lower()

    # 1. Zero-CDN Offline Gate
    ext = EXTERNAL_URL_RE.search(doc)
    if ext:
        errors.append(
            f"External CDN/asset reference detected ({ext.group(0)!r}); studio HTML must be 100% offline self-contained."
        )

    # 2. Universal Taste Craft Anti-Slop Gates
    if TRANSITION_ALL_RE.search(css):
        errors.append("Forbidden 'transition: all' found; animate explicit CSS properties instead.")

    if "prefers-reduced-motion" not in css_lower:
        errors.append("Missing '@media (prefers-reduced-motion: reduce)' accessibility rule.")

    if "tvs-still" not in doc and "export=still" not in doc:
        errors.append("Missing '?export=still' / '.tvs-still' clean still-export support.")

    if EYEBROW_NUM_RE.search(doc):
        warnings.append("Possible decorative heading prefix ('01 /' or '[01/04]') detected; remove unless genuinely sequential.")

    buzz = AI_BUZZWORD_RE.search(doc)
    if buzz:
        warnings.append(f"AI filler buzzword detected ({buzz.group(0)!r}); replace with concrete engineering evidence.")

    # 3. Theme-Specific Color Contract
    found_hexes = {h.lower() for h in HEX_COLOR_RE.findall(css)}
    for bad_hex in rules.get("forbid_colors", []):
        if bad_hex.lower() in found_hexes:
            errors.append(
                f"Theme '{theme_id}' color contract violation: forbidden color '{bad_hex}' found in CSS."
            )

    # 4. Theme-Specific Motion Physics Contract
    for bad_easing in rules.get("forbid_easings", []):
        if bad_easing.lower() in css_lower:
            errors.append(
                f"Theme '{theme_id}' motion physics violation ({theme_cfg.get('motion_physics')}): "
                f"forbidden easing '{bad_easing}' found."
            )

    for req_pat in rules.get("require_patterns", []):
        if req_pat.lower() not in css_lower:
            errors.append(
                f"Theme '{theme_id}' missing required token/motion pattern '{req_pat}'."
            )

    max_allowed_blur = rules.get("max_box_shadow_blur_px")
    if max_allowed_blur is not None:
        observed_blur = parse_max_shadow_blur_px(css)
        if observed_blur > int(max_allowed_blur):
            errors.append(
                f"Theme '{theme_id}' shadow blur {observed_blur}px exceeds contract ceiling {max_allowed_blur}px."
            )

    return {
        "ok": len(errors) == 0,
        "theme": theme_id,
        "motion_physics": theme_cfg.get("motion_physics"),
        "errors": errors,
        "warnings": warnings,
    }


def run_chrome_screenshot(
    chrome_bin: str,
    url: str,
    out_png: Path,
    width: int,
    height: int,
    scale: int = 1,
    virtual_time_ms: int = 2200,
) -> None:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        chrome_bin,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--hide-scrollbars",
        "--disable-extensions",
        f"--window-size={width},{height}",
        f"--force-device-scale-factor={scale}",
        f"--virtual-time-budget={virtual_time_ms}",
        f"--screenshot={out_png}",
        url,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    if proc.returncode != 0 or not out_png.is_file() or out_png.stat().st_size == 0:
        raise RuntimeError(
            f"Chrome screenshot failed (code={proc.returncode}): {proc.stderr.strip()[:500]}"
        )


def auto_trim_bottom_margin(img: Any, keep_pad_px: int = 56) -> Any:
    """Trim uniform or subtly textured background padding from the bottom edge.

    Learns the RGB envelope [min, max] from the bottom-most empty strip so periodic
    textures (paper stipple, dot-matrix, pixel dither, CRT scanlines) trim cleanly.
    """
    rgb = img.convert("RGB")
    w, h = rgb.size
    if h < 120:
        return img

    sample_x = list(range(8, max(9, w - 8), max(1, w // 140)))
    strip_rows = range(max(0, h - 36), h)
    r_min = g_min = b_min = 255
    r_max = g_max = b_max = 0
    for sy in strip_rows:
        for sx in sample_x[::3]:
            r, g, b = rgb.getpixel((sx, sy))
            if r < r_min: r_min = r
            if g < g_min: g_min = g
            if b < b_min: b_min = b
            if r > r_max: r_max = r
            if g > g_max: g_max = g
            if b > b_max: b_max = b

    # Expand envelope slightly for subpixel antialiasing tolerance
    tol = 12
    r_lo, r_hi = r_min - tol, r_max + tol
    g_lo, g_hi = g_min - tol, g_max + tol
    b_lo, b_hi = b_min - tol, b_max + tol

    def row_has_content(y: int) -> bool:
        outliers = 0
        for x in sample_x:
            r, g, b = rgb.getpixel((x, y))
            if not (r_lo <= r <= r_hi and g_lo <= g <= g_hi and b_lo <= b <= b_hi):
                outliers += 1
                if outliers >= 2:
                    return True
        return False

    last_content_y = h - 1
    found = False
    for y in range(h - 1, 0, -2):
        if row_has_content(y):
            last_content_y = y
            found = True
            break

    if not found:
        return img
    crop_h = min(h, last_content_y + keep_pad_px)
    if crop_h < 240:
        crop_h = min(h, 240)
    return img.crop((0, 0, w, crop_h))


def build_dual_scale_contact_sheet(
    desktop_png: Path,
    mobile_png: Path,
    still_png: Path,
    out_sheet: Path,
) -> dict[str, Any]:
    """Assemble Taste Skill's quarter-scale balance check + 1:1 desktop/mobile/still review sheet."""
    from PIL import Image, ImageDraw

    im_desk = auto_trim_bottom_margin(Image.open(desktop_png).convert("RGB"), keep_pad_px=36)
    im_still = auto_trim_bottom_margin(Image.open(still_png).convert("RGB"), keep_pad_px=36)
    im_mob = auto_trim_bottom_margin(Image.open(mobile_png).convert("RGB"), keep_pad_px=36)

    # Quarter-scale thumbnail (25% width of desktop) for Taste composition/whitespace balance audit
    q_w = max(240, im_desk.width // 4)
    q_h = max(140, int(im_desk.height * (q_w / im_desk.width)))
    im_quarter = im_desk.resize((q_w, q_h), Image.Resampling.LANCZOS)

    # Fit desktop & still side-by-side cleanly on a 1400px-wide sheet
    pad = 24
    header_h = 30
    col_w = 660

    def scale_to_w(im: Any, target_w: int) -> Any:
        target_h = int(im.height * (target_w / im.width))
        return im.resize((target_w, target_h), Image.Resampling.LANCZOS)

    desk_s = scale_to_w(im_desk, col_w)
    still_s = scale_to_w(im_still, col_w)
    mob_s = scale_to_w(im_mob, 300)

    top_row_h = max(q_h, mob_s.height) + header_h + pad
    bot_row_h = max(desk_s.height, still_s.height) + header_h + pad
    canvas_w = col_w * 2 + pad * 3
    canvas_h = top_row_h + bot_row_h + pad * 2

    sheet = Image.new("RGB", (canvas_w, canvas_h), (242, 241, 238))
    draw = ImageDraw.Draw(sheet)

    def place(im: Any, x: int, y: int, label: str) -> None:
        draw.text((x, y), label, fill=(45, 45, 42))
        y_img = y + 20
        draw.rectangle([x - 1, y_img - 1, x + im.width, y_img + im.height], outline=(195, 192, 185))
        sheet.paste(im, (x, y_img))

    place(im_quarter, pad, pad, f"1) 1/4 BALANCE CHECK ({q_w}x{q_h})")
    place(mob_s, pad + q_w + pad * 2, pad, f"2) MOBILE 390px ({im_mob.width}x{im_mob.height})")
    y_bot = pad + top_row_h
    place(desk_s, pad, y_bot, f"3) DESKTOP 1:1 INTERACTIVE ({im_desk.width}x{im_desk.height})")
    place(still_s, pad * 2 + col_w, y_bot, f"4) ?export=still SUMMARY ({im_still.width}x{im_still.height})")

    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_sheet, format="PNG", optimize=True)
    return {
        "sheet": str(out_sheet),
        "desktop_px": [im_desk.width, im_desk.height],
        "mobile_px": [im_mob.width, im_mob.height],
        "still_px": [im_still.width, im_still.height],
        "sheet_kb": round(out_sheet.stat().st_size / 1024, 1),
    }


def save_compressed_export(raw_png: Path, out_path: Path, scale: int, max_kb: int) -> dict[str, Any]:
    from PIL import Image

    im = auto_trim_bottom_margin(Image.open(raw_png).convert("RGB"), keep_pad_px=32 * scale)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    suffix = out_path.suffix.lower()

    if suffix == ".webp":
        quality = 90
        while quality >= 65:
            im.save(out_path, format="WEBP", quality=quality, method=6)
            if out_path.stat().st_size <= max_kb * 1024:
                break
            quality -= 6
    else:
        im.save(out_path, format="PNG", optimize=True)
        if out_path.stat().st_size > max_kb * 1024:
            # Gentle adaptive quantization preserves flat paper & crisp CJK edges while shrinking PNG
            quant = im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
            quant.save(out_path, format="PNG", optimize=True)

    kb = round(out_path.stat().st_size / 1024, 1)
    return {
        "output": str(out_path),
        "size_px": [im.width, im.height],
        "size_kb": kb,
        "within_budget": kb <= max_kb,
    }


def cmd_list_themes(_args: argparse.Namespace) -> int:
    manifest = load_manifest()
    for t in manifest["themes"]:
        modes = "/".join(t["modes"])
        print(
            f"- {t['id']:<20} | {t['name_zh']} | modes=[{modes}] | physics={t['motion_physics']}"
        )
        print(f"    components: {', '.join(t['signature_components'])}")
    return 0


def cmd_scaffold(args: argparse.Namespace) -> int:
    theme_cfg = get_theme_entry(args.theme)
    mode = args.mode or theme_cfg["default_mode"]
    if mode not in theme_cfg["modes"]:
        raise SystemExit(f"Invalid mode '{mode}' for theme '{args.theme}'. Choices: {theme_cfg['modes']}")

    base_css = (COMPONENTS_DIR / "base.css").read_text(encoding="utf-8")
    tokens_css = (THEMES_DIR / args.theme / "tokens.css").read_text(encoding="utf-8")
    motion_css = (THEMES_DIR / args.theme / "motion.css").read_text(encoding="utf-8")
    primitives_js = (COMPONENTS_DIR / "studio_primitives.js").read_text(encoding="utf-8")
    safe_title = html_lib.escape(args.title)

    mode_buttons = ""
    if len(theme_cfg["modes"]) > 1:
        btns = "\n".join(
            f'        <button type="button" class="tvs-mode-btn" data-set-mode="{m}">{m.upper()}</button>'
            for m in theme_cfg["modes"]
        )
        mode_buttons = f'      <div class="tvs-hide-still" style="display:flex;gap:6px;">\n{btns}\n      </div>'

    skeleton = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_title}</title>
  <style>
{base_css}
{tokens_css}
{motion_css}
  </style>
</head>
<body data-theme="{args.theme}" data-mode="{mode}">
  <main class="tvs-stage">
    <header style="display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:12px;margin-bottom:20px;">
      <h1 class="tvs-title" style="margin:0;font-size:28px;line-height:1.25;">{safe_title}</h1>
{mode_buttons}
    </header>
    <section id="tvs-content">
      <p style="max-width:62ch;color:var(--tvs-muted);">
        Replace this starter block with domain evidence, inline SVG visual metaphor, and theme-native interactive components from window.TVS.
      </p>
    </section>
  </main>
  <script>
{primitives_js}
    TVS.initStillMode();
    TVS.bindModeToggle('body[data-theme]');
  </script>
</body>
</html>
"""
    out = Path(args.output).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(skeleton, encoding="utf-8")
    print(f"Scaffolded offline studio HTML -> {out} (theme={args.theme}, mode={mode})")
    return 0


def cmd_lint(args: argparse.Namespace) -> int:
    path = Path(args.html).expanduser().resolve()
    if not path.is_file():
        raise SystemExit(f"HTML file not found: {path}")
    result = lint_html_content(path.read_text(encoding="utf-8"), theme_override=args.theme)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        status = "PASS" if result["ok"] else "FAIL"
        print(f"[{status}] {path.name} (theme={result['theme']}, physics={result.get('motion_physics')})")
        for e in result["errors"]:
            print(f"  ERROR: {e}")
        for w in result["warnings"]:
            print(f"  WARN:  {w}")
        if result["ok"] and not result["warnings"]:
            print("  All Taste Craft, offline, palette, and motion-physics checks passed.")
    return 0 if result["ok"] else 1


def cmd_check(args: argparse.Namespace) -> int:
    path = Path(args.html).expanduser().resolve()
    if not path.is_file():
        raise SystemExit(f"HTML file not found: {path}")
    chrome = find_chrome()
    out_sheet = Path(args.out).expanduser().resolve()
    file_url = path.as_uri()

    with tempfile.TemporaryDirectory(prefix="tvs_check_") as td:
        tmp = Path(td)
        desk_png = tmp / "desktop.png"
        mob_png = tmp / "mobile.png"
        still_png = tmp / "still.png"

        run_chrome_screenshot(chrome, file_url, desk_png, args.width, args.height, scale=1)
        run_chrome_screenshot(chrome, file_url, mob_png, 390, 844, scale=1)
        run_chrome_screenshot(
            chrome, f"{file_url}?export=still", still_png, args.width, args.height, scale=1
        )
        info = build_dual_scale_contact_sheet(desk_png, mob_png, still_png, out_sheet)

    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    path = Path(args.html).expanduser().resolve()
    if not path.is_file():
        raise SystemExit(f"HTML file not found: {path}")
    chrome = find_chrome()
    out_path = Path(args.out).expanduser().resolve()
    url = path.as_uri()
    if not args.no_still:
        url = f"{url}?export=still"
    if args.mode:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}mode={args.mode}"

    capture_h = args.height if args.height > 0 else 1800
    with tempfile.TemporaryDirectory(prefix="tvs_export_") as td:
        raw_png = Path(td) / "raw.png"
        run_chrome_screenshot(chrome, url, raw_png, args.width, capture_h, scale=args.scale)
        info = save_compressed_export(raw_png, out_path, scale=args.scale, max_kb=args.max_kb)

    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


def cmd_route_output(args: argparse.Namespace) -> int:
    cfg: dict[str, Any] = {}
    if SECRETARY_CONFIG.is_file():
        try:
            cfg = json.loads(SECRETARY_CONFIG.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            cfg = {}

    mode = cfg.get("mode", "personal")
    sb_dir = Path(cfg.get("second_brain_dir", "~/Documents/Obsidian/second_brain")).expanduser()
    wl_dir = Path(cfg.get("work_local_dir", "~/Documents/Obsidian/work_local")).expanduser()
    today = args.date or dt.date.today().isoformat()
    clean_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", args.slug).strip("_").lower() or "visual"
    stem = f"{today}_{clean_slug}"
    ext = args.ext.lstrip(".")

    if args.scope == "work":
        base = wl_dir / "visuals"
        html_path = base / f"{stem}.html"
        img_path = base / f"{stem}.{ext}"
        requires_sanitize = False
        embed = f"![[{stem}.{ext}]]"
    else:
        html_path = sb_dir / "03_Visuals" / "interactive" / f"{stem}.html"
        img_path = sb_dir / "03_Visuals" / "assets" / f"{stem}.{ext}"
        requires_sanitize = mode == "work"
        embed = f"![[{stem}.{ext}]]"

    payload = {
        "scope": args.scope,
        "machine_mode": mode,
        "requires_sanitize": requires_sanitize,
        "html_path": str(html_path),
        "image_path": str(img_path),
        "obsidian_embed": embed,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="visual_studio.py", description="Taste Visual Studio CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list-themes", help="List all registered style triad families")

    sp_scaf = sub.add_parser("scaffold", help="Generate offline single-file HTML starter")
    sp_scaf.add_argument("--theme", required=True)
    sp_scaf.add_argument("--mode", default=None)
    sp_scaf.add_argument("--title", required=True)
    sp_scaf.add_argument("--output", required=True)

    sp_lint = sub.add_parser("lint", help="Audit HTML against Taste Craft & theme triad contracts")
    sp_lint.add_argument("html")
    sp_lint.add_argument("--theme", default=None)
    sp_lint.add_argument("--json", action="store_true")

    sp_chk = sub.add_parser("check", help="Generate Chrome dual-scale visual review contact sheet")
    sp_chk.add_argument("html")
    sp_chk.add_argument("--out", required=True)
    sp_chk.add_argument("--width", type=int, default=1200)
    sp_chk.add_argument("--height", type=int, default=1400)

    sp_exp = sub.add_parser("export", help="Export 2x compressed ?export=still summary image")
    sp_exp.add_argument("html")
    sp_exp.add_argument("--out", required=True)
    sp_exp.add_argument("--width", type=int, default=1200)
    sp_exp.add_argument("--height", type=int, default=0, help="0 = auto-trim bottom margin")
    sp_exp.add_argument("--scale", type=int, default=2)
    sp_exp.add_argument("--max-kb", type=int, default=300)
    sp_exp.add_argument("--mode", default=None)
    sp_exp.add_argument("--no-still", action="store_true")

    sp_rt = sub.add_parser("route-output", help="Resolve dual-track second_brain vs work_local output paths")
    sp_rt.add_argument("--scope", choices=["personal", "work"], required=True)
    sp_rt.add_argument("--slug", required=True)
    sp_rt.add_argument("--ext", default="webp")
    sp_rt.add_argument("--date", default=None)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    dispatch = {
        "list-themes": cmd_list_themes,
        "scaffold": cmd_scaffold,
        "lint": cmd_lint,
        "check": cmd_check,
        "export": cmd_export,
        "route-output": cmd_route_output,
    }
    return dispatch[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
