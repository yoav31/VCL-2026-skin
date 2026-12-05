# VLC 2026 Skin

A modern, flat skin for VLC media player (Windows / Linux), in four color themes.

![Aurora](previews/VLC-2026-Aurora-preview.png)

## Themes

| Aurora | Sunset | Neon | Light |
|---|---|---|---|
| ![](previews/VLC-2026-Aurora-preview.png) | ![](previews/VLC-2026-Sunset-preview.png) | ![](previews/VLC-2026-Neon-preview.png) | ![](previews/VLC-2026-Light-preview.png) |

## Features

- Resizable window, real maximize/restore, always-on-top pin
- Full-screen control bar (press `i` or the middle mouse button if it does not appear)
- Built-in playlist window (add, remove, sort, load, save)
- Shuffle, repeat (off / all / one), playback speed
- Elapsed and remaining time (total length in the seek-bar tooltip)
- Mini player mode with album art
- Album art shown when playing audio

## Install

1. Download a `.vlt` file from [`skins/`](skins/).
2. Copy it into VLC's `skins` folder (Windows: `C:\Program Files\VideoLAN\VLC\skins`).
3. In VLC: **Tools → Preferences → Interface → Use custom skin**, choose the file, save.
4. Restart VLC.

To switch back: right-click the player → **Interface → Choose Skin → VLC Qt interface**.

Skins are not supported by VLC on macOS.

## Build from source

Requires Python 3 with Pillow (and lxml for validation) and the DejaVu fonts (`fonts-dejavu` on Debian/Ubuntu).

```bash
cd src
pip install pillow lxml
python build3.py            # all themes -> ../build/*.vlt
python build3.py Aurora     # one theme
python validate.py skin.dtd ../build/Aurora/skin/theme.xml
python sheet.py             # preview images -> ../build/*-preview.png
```

Set `VLC_SKIN_OUT` to change the output folder.

Note: VLC's skin engine does not blend semi-transparent pixels, so every bitmap is pre-composited
(each pixel is either fully opaque or fully transparent).

---

## בעברית

סקין מודרני ושטוח לנגן VLC (‏Windows ו-Linux), בארבע ערכות צבעים.

**התקנה:** מורידים קובץ ‎`.vlt`‎ מהתיקייה `skins`, מעתיקים לתיקיית ה-skins של VLC,
ואז **כלים ← העדפות ← "שימוש במעטפת מותאמת אישית"**, בוחרים את הקובץ, שומרים ומפעילים מחדש את VLC.

## License

Skin artwork and code: MIT (see `LICENSE`). Bundled DejaVu fonts are under the
[DejaVu Fonts License](https://dejavu-fonts.github.io/License.html).
