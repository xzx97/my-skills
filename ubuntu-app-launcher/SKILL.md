---
name: ubuntu-app-launcher
description: >-
  Creates desktop shortcuts (.desktop files) and high-resolution icons on Ubuntu/Linux
  for manually downloaded software folders, Electron apps, AppImages, portable packages,
  and standalone binaries. Use whenever the user wants to add an application to their
  Ubuntu app grid, dock, application menu, or "launchpad".
---

# Ubuntu App Launcher & Desktop Shortcut Creator

This skill provides step-by-step procedures and automated tools to register portable applications, downloaded folders, Electron apps, and AppImages into the Ubuntu desktop environment (GNOME / XDG Application Menu / Launchpad).

## Quick Execution

You can run the automated helper script [create_desktop_entry.py](./scripts/create_desktop_entry.py) to automatically inspect the directory, extract or locate the icon, generate the `.desktop` file, and refresh system caches:

```bash
python3 <skill-dir>/scripts/create_desktop_entry.py \
  --app-dir "<path-to-app-folder>" \
  [--name "<App Name>"] \
  [--icon "<icon-path-or-url>"] \
  [--exec "<path-to-binary>"]
```

---

## Detailed Manual Workflow

If performing the steps manually or customizing specific properties:

### 1. Identify Executable Binary & Permissions
1. Locate the main executable inside the folder (e.g. `antigravity`, `code`, `app.AppImage`).
2. Ensure the binary has executable permissions:
   ```bash
   chmod +x /path/to/binary
   ```
3. Check `package.json` or metadata files to obtain the official `productName`, `version`, and `description`.

### 2. Extract or Obtain High-Resolution Icon
1. **From Electron Packages (`resources/app.asar`)**:
   - Many Electron applications pack `icon.png` inside `resources/app.asar`.
   - Extract it via Python struct/json or `[create_desktop_entry.py](./scripts/create_desktop_entry.py)`.
2. **From Directory Search**:
   - Check for `.png`, `.svg`, `.ico` files in the folder.
3. **From Official Web Assets**:
   - If not bundled, search official web pages or GitHub releases for high-res transparent PNG/SVG logos and download them.
4. **Placement**:
   - Save the icon to `~/.local/share/icons/<app-id>.png`
   - Save a copy to `~/.local/share/icons/hicolor/512x512/apps/<app-id>.png`

### 3. Create Desktop File
Create `~/.local/share/applications/<app-id>.desktop` with standard XDG format:

```ini
[Desktop Entry]
Version=1.0
Type=Application
Name=<App Display Name>
Comment=<Brief description>
Exec=/absolute/path/to/binary %U
Icon=/home/<username>/.local/share/icons/<app-id>.png
Terminal=false
Categories=Development;Utility;
StartupWMClass=<app-id>
MimeType=x-scheme-handler/<app-id>;
```

Set permissions:
```bash
chmod 755 ~/.local/share/applications/<app-id>.desktop
```

### 4. Validate & Update Desktop Caches
1. Validate syntax:
   ```bash
   desktop-file-validate ~/.local/share/applications/<app-id>.desktop
   ```
2. Refresh application and icon caches:
   ```bash
   update-desktop-database ~/.local/share/applications
   gtk-update-icon-cache -f -t ~/.local/share/icons/hicolor
   ```

### 5. Verification
Verify the application appears in the system application menu (`~/.local/share/applications/`) and launches correctly.

For more information on the Desktop Entry specifications, see [desktop_spec.md](./references/desktop_spec.md).
