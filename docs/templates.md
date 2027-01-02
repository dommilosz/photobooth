# Print designs

Fourteen designs are included. Each one is a single file in [templates/](../templates), and your own are added the same way.

![The fourteen designs](images/designs.jpg)

| Strips, two on a sheet | Photos | Whole sheets, 10 × 15 cm | Photos |
| --- | --- | --- | --- |
| `strip_4_classic` Classic | 4 | `full_1_plus_2` Big and small | 3 |
| `strip_3_large` Big three | 3 | `full_comic` Comic | 3 |
| `strip_botanic` Garden | 3 | `full_snapshots` Snapshots | 3 |
| `strip_confetti` Confetti | 3 | `full_grid_4` Grid, wide | 4 |
| `strip_disco` Disco | 3 | `full_cover` Cover | 1 |
| `strip_film` Film | 4 | `full_postcard` Postcard, wide | 1 |
| `strip_retro` Seventies | 3 | `full_wanted` Wanted | 1 |

The name and the date come from **Settings → Event**. Words such as "Wanted" are in the language of the booth. The fonts are in
[assets/fonts](../assets/fonts) with their licences, and a design may use all of them.

## Make your own

The easiest way is to copy one of the files, give it a new name and open it in [Inkscape](https://inkscape.org) or a text editor.

1. Save it as `templates/my_party.svg` on the booth.
2. Press **Settings → Designs → Look for new designs** and tap it, so that guests may choose it.
3. Take a few photos and print one sheet before the event.

`git pull` leaves files with names of your own alone.

### Size

| Kind | Size | In pixels at 300 DPI |
| --- | --- | --- |
| One strip. The booth prints it twice, side by side. | 50 × 148 mm | 591 × 1748 |
| Whole sheet | 100 × 148 mm | 1181 × 1748, or 1748 × 1181 for a wide one |

An SVG only needs these proportions in its `viewBox`. A design for 10 × 15 cm, 1181 × 1772 pixels, fits as well: it gets one
percent lower. A design that is less than half as wide as it is high is a strip, everything else is a whole sheet.

Keep words 4 mm away from the edge. The printer draws a little more than the paper holds, and the edge is cut off.

### Photos

A photo goes wherever the design has a shape filled with the colour `#88a201`. It can be a rectangle, a circle, a polygon or any
other path, and it can be tilted.

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 591 1772">
  <title>My party</title>
  <title lang="pl">Moja impreza</title>
  <rect width="591" height="1772" fill="#fff4e0"/>
  <rect x="45" y="45" width="501" height="400" fill="#88a201"/>
  <rect x="45" y="480" width="501" height="400" fill="#88a201" transform="rotate(-3 295 680)"/>
  <circle cx="295" cy="1140" r="210" fill="#88a201"/>
  <path d="M90 420 l60 60 l-80 20 z" fill="#ff6b57"/>
  <text x="295" y="1560" font-family="Pacifico" font-size="90" fill="#2c3a8c"
        text-anchor="middle" data-max-width="480" data-lines="2">{event}</text>
  <text x="295" y="1660" font-family="Rubik" font-size="28" fill="#2c3a8c"
        text-anchor="middle">{date}</text>
</svg>
```

- What comes later in the file lies on top, like the red triangle in the example.
- On a strip, photos are taken from top to bottom. On a whole sheet, row by row from left to right.
- Guests see each photo on the screen in the shape it gets on the print, so nobody is cut off by surprise.
- The camera takes wide photos. In a high and narrow shape only their middle is used.

### Words

| In the file | What it does |
| --- | --- |
| `{event}`, `{date}` | Filled in for every event |
| `data-max-width="480"` | A longer text is made smaller until it fits this width |
| `data-lines="2"` | Together with the line above: a long name may take two lines before it gets too small |
| `data-lang="en"`, `data-lang="pl"` | Only drawn when the booth speaks this language. Works on every element. |
| `data-look="sepia"` on `<svg>` | This look is chosen at first. Names: `glow`, `vivid`, `golden`, `vintage`, `sepia`, `mono`, `pop` |
| `<title>` | Name of the design on the screen |

Try your design with the longest name that you can think of, with a `g` or `y` in it.

The program draws with Qt, which knows [SVG Tiny](https://doc.qt.io/qt-5/svgrendering.html) only. Blur, filters, masks and clip
paths do not work. Draw a soft shadow as several transparent shapes, or use a PNG. In Inkscape, save as *Plain SVG*. Turn text
in a font that the booth does not have into a path.

### PNG instead of SVG

A PNG with the sizes above works too. Photos go where it is fully transparent, or where it has rectangles in `#88a201` with at
least 2 pixels between them. Name and date cannot be filled in.

### One photo in several places

A small text file next to the design, `templates/my_party.meta.yaml`, says which photo goes where:

```yaml
name: My party              # name on the screen
capture_count: 2            # photos per session
slot_mapping: [0, 1, 0]     # for every place, the number of its photo, from 0
category: strip             # strip or full; only when the proportions do not tell
look: sepia                 # as data-look above
```

Every line is optional.

## When a design does not show up

Designs with a mistake are left out, so that guests never see them. The log says why: `journalctl -u photobooth | grep Template`.
This command lists all of them:

```bash
cd /opt/photobooth
PYTHONPATH=src QT_QPA_PLATFORM=offscreen python3 -c "
from photobooth.compose.template_registry import TemplateRegistry
from photobooth.config import load_config
for d in TemplateRegistry(load_config()).list_modes():
    print(d.mode_id, d.capture_count, 'photos', 'ok' if d.valid else d.error)
"
```
