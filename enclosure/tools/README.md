# Scripts behind the enclosure files

You do not need these to build the booth. They are here so that the converted files, the plan and the pictures can be made again
after a change. All paths are relative to this folder, and every script finds its own input files.

| Script | Makes | Needs |
| --- | --- | --- |
| [fusion/f3z_to_step.py](fusion/f3z_to_step.py) | STEP, STL and GLB files in [../fusion](../fusion/README.md) from the Fusion archive | `pip install cadquery-ocp-novtk zstandard numpy` |
| [check_stl.py](check_stl.py) | nothing; tells whether STL files are closed, with size and volume | `numpy` |
| [plan/boards.py](plan/boards.py) | `boards.json`, all holes and openings read from [../boards](../boards) | `numpy` |
| [plan/make_plan.py](plan/make_plan.py) | `plan.html`, the eight pages | Python only |
| [plan/to_pdf.js](plan/to_pdf.js) | the PDF plan and its drawings as `../images/plan-*.png` | Node.js, `npm install playwright` |
| [model/make_glb.py](model/make_glb.py) | `../photobooth-with-mounts.glb` from a model exported by 3D Builds | `numpy` |
| [pictures/render.js](pictures/render.js) | all `../images/*.jpg` | Node.js, `npm install`, see below |

## The plan

The drawings are made from the board files, not typed in by hand, so the plan always matches the boards.

```bash
cd plan
python3 boards.py
python3 make_plan.py
npm install playwright && npx playwright install chromium
node to_pdf.js
```

`to_pdf.js` prints how much room each page has left above its footer, and fails when a page is too full. The texts are in
`make_plan.py`. The PDF in this repository was made smaller afterwards with Ghostscript:

```bash
gs -q -dNOPAUSE -dBATCH -dSAFER -sDEVICE=pdfwrite -dCompatibilityLevel=1.6 -dPDFSETTINGS=/prepress \
   -dColorImageDownsampleType=/Bicubic -dColorImageResolution=250 -dDownsampleColorImages=true \
   -sOutputFile=small.pdf ../../drilling-foil-and-cable-plan.pdf
```

## The pictures

```bash
cd pictures
npm install && npx playwright install chromium
node render.js            # all pictures
node render.js step-06    # only the ones whose name starts with step-06
```

[pictures.json](pictures/pictures.json) lists the pictures: which parts to show, what to pull apart, the labels and the camera.
`wood.py` draws the grain of the foil.

## The Fusion archive

```bash
python3 fusion/f3z_to_step.py --list    # the bodies in the archive
python3 fusion/f3z_to_step.py           # writes ../fusion/step, stl and photobooth-fusion.*
python3 check_stl.py ../fusion/stl/*.stl
```

The script rebuilds planes, cylinders and cones, which is all that the parts of this booth have. A part with freeform surfaces
has to be exported from Fusion itself.
