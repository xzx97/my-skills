#!/usr/bin/env python3
"""Automated unit & falsification test suite for taste-visual-studio."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import visual_studio as vs  # noqa: E402


class TestTasteVisualStudio(unittest.TestCase):
    def test_all_seven_themes_registered_and_complete(self) -> None:
        manifest = vs.load_manifest()
        ids = [t["id"] for t in manifest["themes"]]
        expected = {
            "academic_sage",
            "eink_monograph",
            "editorial_atelier",
            "ink_wash_xuan",
            "industrial_hardware",
            "bento_precision",
            "retro_pixel_os",
        }
        self.assertEqual(set(ids), expected)
        for tid in expected:
            tdir = SKILL_ROOT / "themes" / tid
            self.assertTrue((tdir / "contract.md").is_file(), f"Missing contract.md for {tid}")
            self.assertTrue((tdir / "tokens.css").is_file(), f"Missing tokens.css for {tid}")
            self.assertTrue((tdir / "motion.css").is_file(), f"Missing motion.css for {tid}")

    def test_scaffold_all_themes_pass_lint_zero_errors(self) -> None:
        manifest = vs.load_manifest()
        with tempfile.TemporaryDirectory() as td:
            for t in manifest["themes"]:
                tid = t["id"]
                out = Path(td) / f"{tid}.html"
                rc = vs.main(["scaffold", "--theme", tid, "--title", f"Test {tid}", "--output", str(out)])
                self.assertEqual(rc, 0)
                res = vs.lint_html_content(out.read_text(encoding="utf-8"))
                self.assertTrue(res["ok"], f"Scaffold failed lint for {tid}: {res['errors']}")

    def test_falsification_1_retro_pixel_rejects_smooth_easing_and_blur_shadow(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "pixel.html"
            vs.main(["scaffold", "--theme", "retro_pixel_os", "--title", "Pixel Test", "--output", str(out)])
            bad = out.read_text(encoding="utf-8").replace(
                "</style>",
                ".illegal { transition: transform 300ms ease-in-out; box-shadow: 0 4px 12px rgba(0,0,0,0.3); }\n</style>",
            )
            res = vs.lint_html_content(bad)
            self.assertFalse(res["ok"])
            joined = "\n".join(res["errors"])
            self.assertIn("ease-in-out", joined)
            self.assertIn("shadow blur", joined)

    def test_falsification_1_academic_sage_rejects_pure_black_and_neon(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "acad.html"
            vs.main(["scaffold", "--theme", "academic_sage", "--title", "Acad Test", "--output", str(out)])
            bad = out.read_text(encoding="utf-8").replace(
                "</style>",
                ".harsh { color: #000000; background: #a855f7; transition: all 200ms; }\n</style>",
            )
            res = vs.lint_html_content(bad)
            self.assertFalse(res["ok"])
            joined = "\n".join(res["errors"])
            self.assertIn("#000000", joined)
            self.assertIn("#a855f7", joined)
            self.assertIn("transition: all", joined)

    def test_falsification_2_external_cdn_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "cdn.html"
            vs.main(["scaffold", "--theme", "editorial_atelier", "--title", "CDN Test", "--output", str(out)])
            bad = out.read_text(encoding="utf-8").replace(
                "</head>",
                '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter" />\n</head>',
            )
            res = vs.lint_html_content(bad)
            self.assertFalse(res["ok"])
            self.assertTrue(any("External CDN" in e for e in res["errors"]))

    def test_route_output_separates_personal_and_work(self) -> None:
        proc_p = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "visual_studio.py"), "route-output", "--scope", "personal", "--slug", "Flow Trap"],
            capture_output=True,
            text=True,
            check=True,
        )
        data_p = json.loads(proc_p.stdout)
        self.assertIn("03_Visuals/interactive/", data_p["html_path"])
        self.assertIn("03_Visuals/assets/", data_p["image_path"])

        proc_w = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "visual_studio.py"), "route-output", "--scope", "work", "--slug", "Host Triage"],
            capture_output=True,
            text=True,
            check=True,
        )
        data_w = json.loads(proc_w.stdout)
        self.assertIn("work_local/visuals/", data_w["html_path"])
        self.assertFalse(data_w["requires_sanitize"])

    def test_falsification_3_live_chrome_check_and_still_export_under_300kb(self) -> None:
        try:
            vs.find_chrome()
        except SystemExit:
            self.skipTest("Chrome not installed in test environment")

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            html_path = tmp / "atelier_demo.html"
            sheet_path = tmp / "check_sheet.png"
            webp_path = tmp / "summary.webp"
            png_path = tmp / "summary.png"

            vs.main(["scaffold", "--theme", "editorial_atelier", "--title", "Atelier Smoke", "--output", str(html_path)])
            rc_chk = vs.main(["check", str(html_path), "--out", str(sheet_path)])
            self.assertEqual(rc_chk, 0)
            self.assertTrue(sheet_path.is_file() and sheet_path.stat().st_size > 5000)

            rc_webp = vs.main(["export", str(html_path), "--out", str(webp_path), "--scale", "2", "--max-kb", "300"])
            self.assertEqual(rc_webp, 0)
            self.assertTrue(webp_path.is_file())
            self.assertLessEqual(webp_path.stat().st_size, 300 * 1024)
            from PIL import Image
            with Image.open(webp_path) as im:
                self.assertLess(im.height, 2000, f"Expected auto-trim on empty bottom, got {im.size}")

            rc_png = vs.main(["export", str(html_path), "--out", str(png_path), "--scale", "2", "--max-kb", "300"])
            self.assertEqual(rc_png, 0)
            self.assertTrue(png_path.is_file())
            self.assertLessEqual(png_path.stat().st_size, 300 * 1024)


if __name__ == "__main__":
    unittest.main()
