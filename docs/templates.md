# Custom print templates

## Requirements

- PNG at **300 DPI**, or an SVG
- Exact print size: 1181×1772 px (10×15 cm) for a full sheet, 591×1772 px (5×15 cm) for a strip
- Photo slots = **fully transparent** rectangles (alpha = 0, PNG only) or **#88a201** marker rectangles
- **Strip** templates: one **5×15 cm** strip; the app tiles two copies edge-to-edge onto a **10×15 cm** print sheet
- **Full** templates: design the entire 10×15 cm sheet
- Opaque borders/graphics between slots (≥2 px gap)
- Slots ordered top-to-bottom, left-to-right for capture sequence

## Sidecar (`my_layout.meta.yaml`)

Optional. Without it the name comes from the file, the category from the width of the picture, and
every slot gets its own photo. Add one to choose the name or to use a photo in several slots:

```yaml
name: "My Event"
capture_count: 4
slot_mapping: [0, 1, 2, 3]  # one index per slot on the template PNG
sheet_mm: [100, 150]
cups_media: "Postcard"
category: strip   # or full
```

- `capture_count` — how many photos to take per session
- `slot_mapping` — one index per detected slot on the template PNG (for strip layouts this is a single column; the print sheet duplicates it side by side)
- `cups_media` — for Selphy use `Postcard` only. Do **not** use strip-half sizes like `w192h288` — CUPS will split one job into 2 pages.

## Install

1. Add `templates/my_layout.png` (or `.svg`), and `templates/my_layout.meta.yaml` if you need one
2. Settings → **Reload templates from disk**
3. Select the new card in the layout picker

## Validate

Run slot detection:

```bash
PYTHONPATH=src python -c "
from photobooth.compose.template_registry import TemplateRegistry
from photobooth.config import load_config
r = TemplateRegistry(load_config())
s = r.load('my_layout')
print(len(s.slots), 'slots', 'valid=', s.valid, s.error)
"
```
