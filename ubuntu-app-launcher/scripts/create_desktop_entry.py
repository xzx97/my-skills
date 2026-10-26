#!/usr/bin/env python3
"""
create_desktop_entry.py

Automates the creation of Ubuntu/Linux desktop shortcuts (.desktop files) and icons
for portable application folders, AppImages, Electron packages, and standalone binaries.
"""

import argparse
import json
import os
import re
import shutil
import stat
import struct
import subprocess
import sys
import urllib.request


def extract_icon_from_asar(asar_path, output_path):
    """Attempt to extract icon.png from Electron app.asar."""
    if not os.path.isfile(asar_path):
        return False
    try:
        with open(asar_path, "rb") as f:
            f.seek(4)
            f.read(8)
            header_len = struct.unpack("<I", f.read(4))[0]
            base_offset = 16 + header_len
            header_json = f.read(header_len).decode("utf-8", errors="ignore")
            data = json.loads(header_json)

            def search_icon(d, current_path=""):
                if "files" in d:
                    for k, v in d["files"].items():
                        path = f"{current_path}/{k}" if current_path else k
                        if k.lower() in ("icon.png", "app.png", "logo.png") or (
                            k.lower().endswith(".png") and "icon" in k.lower()
                        ):
                            return v
                        res = search_icon(v, path)
                        if res:
                            return res
                return None

            icon_node = search_icon(data)
            if icon_node and "offset" in icon_node and "size" in icon_node:
                offset = int(icon_node["offset"])
                size = int(icon_node["size"])
                f.seek(base_offset + offset)
                icon_bytes = f.read(size)
                with open(output_path, "wb") as out:
                    out.write(icon_bytes)
                return True
    except Exception as e:
        print(f"[!] Warning: failed to parse asar file: {e}", file=sys.stderr)
    return False


def find_app_icon(app_dir, temp_icon_path):
    """Find or extract the best icon from the application folder."""
    # 1. Check for Electron app.asar
    asar_path = os.path.join(app_dir, "resources", "app.asar")
    if os.path.isfile(asar_path):
        if extract_icon_from_asar(asar_path, temp_icon_path):
            return temp_icon_path

    # 2. Search for existing image files
    candidates = []
    for root, _, files in os.walk(app_dir):
        for file in files:
            lower = file.lower()
            if lower.endswith((".png", ".svg", ".ico")):
                full_path = os.path.join(root, file)
                score = 0
                if "icon" in lower or "logo" in lower:
                    score += 10
                if lower.endswith(".svg"):
                    score += 5
                elif lower.endswith(".png"):
                    score += 3
                # Prefer larger files as proxy for resolution
                try:
                    score += min(os.path.getsize(full_path) // 1024, 10)
                except OSError:
                    pass
                candidates.append((score, full_path))

    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        return candidates[0][1]

    return None


def find_executable(app_dir):
    """Find the most likely executable binary in the application folder."""
    binaries = []
    for root, _, files in os.walk(app_dir):
        # Don't delve too deep into node_modules or locales
        rel_root = os.path.relpath(root, app_dir)
        if any(part in rel_root for part in ("node_modules", "locales", "resources")):
            continue
        for file in files:
            full_path = os.path.join(root, file)
            try:
                st = os.stat(full_path)
                is_exec = bool(st.st_mode & (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH))
                if is_exec and not file.endswith((".so", ".pak", ".bin", ".dat", ".sh")):
                    binaries.append(full_path)
            except OSError:
                pass

    if binaries:
        # Sort by depth and name
        binaries.sort(key=lambda x: len(x.split(os.sep)))
        return binaries[0]
    return None


def parse_package_metadata(app_dir):
    """Extract metadata if package.json or app.asar exists."""
    meta = {}
    pkg_json_path = os.path.join(app_dir, "package.json")
    if os.path.isfile(pkg_json_path):
        try:
            with open(pkg_json_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
        except Exception:
            pass

    if not meta:
        asar_path = os.path.join(app_dir, "resources", "app.asar")
        if os.path.isfile(asar_path):
            try:
                with open(asar_path, "rb") as f:
                    f.seek(4)
                    f.read(8)
                    header_len = struct.unpack("<I", f.read(4))[0]
                    base_offset = 16 + header_len
                    header_json = f.read(header_len).decode("utf-8", errors="ignore")
                    data = json.loads(header_json)
                    pkg_node = data.get("files", {}).get("package.json")
                    if pkg_node and "offset" in pkg_node and "size" in pkg_node:
                        f.seek(base_offset + int(pkg_node["offset"]))
                        raw = f.read(int(pkg_node["size"])).decode("utf-8", errors="ignore")
                        meta = json.loads(raw)
            except Exception:
                pass
    return meta


def main():
    parser = argparse.ArgumentParser(
        description="Create Ubuntu Desktop shortcuts and icons for portable apps."
    )
    parser.add_argument("--name", help="Display name of the application")
    parser.add_argument("--app-dir", help="Path to application directory", required=True)
    parser.add_argument("--exec", dest="exec_bin", help="Path to executable binary (optional)")
    parser.add_argument("--icon", help="Path or URL to application icon (optional)")
    parser.add_argument("--comment", help="Description / comment for application")
    parser.add_argument("--categories", default="Development;IDE;Utility;", help="Desktop categories")
    parser.add_argument("--wmclass", help="StartupWMClass window identifier")
    parser.add_argument("--terminal", action="store_true", help="Run application in a terminal")

    args = parser.parse_args()

    app_dir = os.path.abspath(os.path.expanduser(args.app_dir))
    if not os.path.isdir(app_dir):
        print(f"Error: app-dir does not exist: {app_dir}", file=sys.stderr)
        sys.exit(1)

    metadata = parse_package_metadata(app_dir)
    app_name = args.name or metadata.get("productName") or metadata.get("name") or os.path.basename(app_dir)
    app_id = re.sub(r"[^a-zA-Z0-9_\-]", "", app_name.lower().replace(" ", "-"))
    comment = args.comment or metadata.get("description") or f"{app_name} Application"

    exec_bin = args.exec_bin
    if not exec_bin:
        exec_bin = find_executable(app_dir)
        if not exec_bin:
            print(f"Error: could not automatically determine executable binary in {app_dir}. Specify --exec.", file=sys.stderr)
            sys.exit(1)
    else:
        exec_bin = os.path.abspath(os.path.expanduser(exec_bin))

    if not os.path.isfile(exec_bin):
        print(f"Error: executable not found: {exec_bin}", file=sys.stderr)
        sys.exit(1)

    # Ensure executable permissions
    os.chmod(exec_bin, os.stat(exec_bin).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    home = os.path.expanduser("~")
    icons_dir = os.path.join(home, ".local/share/icons")
    hicolor_dir = os.path.join(home, ".local/share/icons/hicolor/512x512/apps")
    apps_dir = os.path.join(home, ".local/share/applications")

    os.makedirs(icons_dir, exist_ok=True)
    os.makedirs(hicolor_dir, exist_ok=True)
    os.makedirs(apps_dir, exist_ok=True)

    dest_icon_file = os.path.join(icons_dir, f"{app_id}.png")
    dest_hicolor_file = os.path.join(hicolor_dir, f"{app_id}.png")

    # Locate or download icon
    icon_source = args.icon
    if icon_source and (icon_source.startswith("http://") or icon_source.startswith("https://")):
        print(f"[*] Downloading icon from {icon_source}...")
        try:
            urllib.request.urlretrieve(icon_source, dest_icon_file)
            shutil.copyfile(dest_icon_file, dest_hicolor_file)
        except Exception as e:
            print(f"Error downloading icon: {e}", file=sys.stderr)
            sys.exit(1)
    elif icon_source and os.path.isfile(os.path.expanduser(icon_source)):
        src = os.path.expanduser(icon_source)
        shutil.copyfile(src, dest_icon_file)
        shutil.copyfile(src, dest_hicolor_file)
    else:
        print("[*] Searching application directory for icon...")
        found_icon = find_app_icon(app_dir, dest_icon_file)
        if found_icon and found_icon != dest_icon_file:
            shutil.copyfile(found_icon, dest_icon_file)
            shutil.copyfile(found_icon, dest_hicolor_file)
        elif not found_icon:
            print("[!] Warning: No icon found automatically. Desktop file will reference default system icon.")
            dest_icon_file = app_id

    wmclass = args.wmclass or metadata.get("name") or app_name

    desktop_content = f"""[Desktop Entry]
Version=1.0
Type=Application
Name={app_name}
Comment={comment}
Exec={exec_bin} %U
Icon={dest_icon_file}
Terminal={"true" if args.terminal else "false"}
Categories={args.categories}
StartupWMClass={wmclass}
"""

    desktop_path = os.path.join(apps_dir, f"{app_id}.desktop")
    with open(desktop_path, "w", encoding="utf-8") as f:
        f.write(desktop_content)
    os.chmod(desktop_path, 0o755)

    print(f"[✓] Created desktop entry: {desktop_path}")
    print(f"[✓] Configured icon: {dest_icon_file}")

    # Validate desktop file
    if shutil.which("desktop-file-validate"):
        res = subprocess.run(["desktop-file-validate", desktop_path], capture_output=True, text=True)
        if res.returncode == 0:
            print("[✓] Desktop file validation passed.")
        else:
            print(f"[!] Validation warning:\n{res.stderr}")

    # Refresh desktop database & icon cache
    if shutil.which("update-desktop-database"):
        subprocess.run(["update-desktop-database", apps_dir], capture_output=True)
    if shutil.which("gtk-update-icon-cache"):
        subprocess.run(["gtk-update-icon-cache", "-f", "-t", os.path.join(home, ".local/share/icons/hicolor")], capture_output=True)

    print(f"\nSuccessfully installed '{app_name}' to the Ubuntu application launcher!")


if __name__ == "__main__":
    main()
