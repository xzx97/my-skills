# Linux / Ubuntu Desktop Entry & Icon Guide

This reference document outlines key conventions for creating application shortcuts on Ubuntu and other XDG-compliant Linux desktop environments (GNOME, KDE Plasma, XFCE).

## Key Paths

| Purpose | Standard Path |
| :--- | :--- |
| User Desktop Entries | `~/.local/share/applications/<app-id>.desktop` |
| System Desktop Entries | `/usr/share/applications/<app-id>.desktop` |
| User Icons (Direct) | `~/.local/share/icons/<icon-name>.png` |
| User Icons (HiColor Theme) | `~/.local/share/icons/hicolor/<size>/apps/<icon-name>.png` |
| User Icons (Scalable) | `~/.local/share/icons/hicolor/scalable/apps/<icon-name>.svg` |

## Minimal Desktop File Structure

```ini
[Desktop Entry]
Version=1.0
Type=Application
Name=App Name
Comment=Description of the application
Exec=/absolute/path/to/binary %U
Icon=/home/username/.local/share/icons/app-name.png
Terminal=false
Categories=Utility;Development;
StartupWMClass=app-name
```

## Common Application Types & Icon Sources

1. **Electron Applications**:
   - Usually packaged with `resources/app.asar`.
   - `app.asar` typically contains `/icon.png` (often 512x512 PNG).
   - Package name and product details can be found in `package.json` inside `app.asar`.

2. **AppImage Packages**:
   - Can extract contents with `--appimage-extract` to locate the icon.
   - Or mount temporarily to grab `.DirIcon`.

3. **Standalone Binaries (e.g. Go/Rust/C++)**:
   - Look for SVG or PNG assets in the bundle or repo.
   - If not present in package, search online for high-resolution PNG / SVG logo with transparent background.

## Database & Cache Updates

Always run after installing or modifying entries:
```bash
update-desktop-database ~/.local/share/applications
gtk-update-icon-cache -f -t ~/.local/share/icons/hicolor
```
