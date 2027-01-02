"""Lay the drawings out on eight A4 pages and write plan.html; to_pdf.js prints it."""
from pathlib import Path

import cables
import drilling as d
import paper
from drawing import JIG, NEW, OLD, num

HERE = Path(__file__).resolve().parent
PHOTO = "../../images/front.jpg"

CSS = """@page{size:A4 landscape;margin:0}*{box-sizing:border-box}
body{margin:0;font-family:Inter,"DejaVu Sans",sans-serif;color:#1d2125;font-size:9.6pt;line-height:1.42;-webkit-print-color-adjust:exact}
.pg{width:297mm;height:210mm;padding:9mm 11mm 8mm;position:relative;page-break-after:always;overflow:hidden}.pg:last-child{page-break-after:auto}
.two{display:grid;grid-template-columns:1fr 1fr;gap:6mm;align-items:start}
section{display:flex;flex-direction:column;align-items:center}
header{align-self:stretch;display:flex;justify-content:space-between;align-items:baseline;border-bottom:.4mm solid #1d2125;padding-bottom:1mm;margin-bottom:1.5mm}
h1{font-size:20pt;line-height:1.15;margin:0 0 2mm;letter-spacing:-.01em}h2{font-size:14pt;margin:0;line-height:1.2}header p{margin:0;color:#4a5159;font-size:9pt}h3{font-size:11.5pt;margin:0 0 1.5mm}
section ol{align-self:stretch;margin:2mm 0 0;padding-left:5mm;font-size:9.2pt}section li{margin:0 0 .5mm}
.foot{position:absolute;left:11mm;right:11mm;bottom:4mm;font-size:7.8pt;color:#4a5159;display:flex;justify-content:space-between}
table{border-collapse:collapse;width:100%;font-size:9.2pt}th{text-align:left;font-weight:600;border-bottom:.35mm solid #1d2125;padding:1mm 2mm 1mm 0;vertical-align:bottom}
td{border-bottom:.15mm solid #c9ced3;padding:1.1mm 2mm 1.1mm 0;vertical-align:top}td:first-child{font-weight:600;white-space:nowrap}
.a{color:#1f6f77;font-weight:700}.lead{max-width:255mm;margin:0 0 3mm;font-size:10.2pt}
.cols{display:grid;grid-template-columns:168mm 1fr;gap:12mm}.key{display:grid;grid-template-columns:7mm 1fr 7mm 1fr;gap:.6mm 2mm;align-items:center}.key svg{width:6.4mm;height:6.4mm}
.steps{margin:0;padding-left:5mm}.steps li{margin:0 0 1mm}img{display:block}
.tri{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8mm;margin-top:4mm}.side{display:grid;grid-template-columns:1fr 1fr;gap:9mm;margin-top:3mm}"""

PAGES = 8
A, B, C = (f'<span class="a">{x}</span>' for x in "ABC")


def key(c, fill, cross=True):
    marks = f'<path d="M.4 3.5h1.75M4.85 3.5h1.75M3.5 .4v1.75M3.5 4.85v1.75" stroke="{c}" stroke-width=".3"/>' if cross else ""
    return f'<svg viewBox="0 0 7 7"><circle cx="3.5" cy="3.5" r="1.35" fill="{fill}" stroke="{c}" stroke-width=".6"/>{marks}</svg>'


def foot(n):
    return ('<div class="foot"><span>Photobooth with a SELPHY CP1500. The drawings are reduced, so measure on the board, not on the paper. '
            f'All dimensions in millimetres.</span><span>{n} / {PAGES}</span></div>')


def items(xs, tag="ol", cls="", start=None):
    c = f' class="{cls}"' if cls else ""
    s = f' start="{start}"' if start else ""
    return f"<{tag}{c}{s}>" + "".join(f"<li>{x}</li>" for x in xs) + f"</{tag}>"


def card(title, view, drawing, notes):
    """One board. data-image is the name of the picture that to_pdf.js saves for the assembly guide."""
    image = f"plan-{title.lower().replace(' ', '-')}"
    return (f'<section><header><h2>{title}</h2><p>{view}</p></header>'
            f'<div data-image="{image}" style="display:grid;justify-items:center">{drawing.svg()}</div>{items(notes)}</section>')


def pair(left, right, n):
    return f'<div class="pg"><div class="two">{left}{right}</div>{foot(n)}</div>'


def overview():
    rows = [
        ("Front 260 × 380", f"{A}, 4 blind", "2 blind", "two openings, page 8"),
        ("Left side 200 × 380", f"{B}, 4 blind", "6 blind", "window 148 × 46"),
        ("Right side 200 × 380", f"{B}, 4 blind", "7 blind", "window 148 × 46"),
        ("Top 260 × 220", f"{C}, 4 blind", "2 blind", ""),
        ("Bottom 260 × 220", f"{C}, 4 through", "4 through, 2 through Ø6", ""),
        ("Back 260 × 380", f"{A}, 4 through", "2 through", "Ø60, Ø35, notch 12 × 30"),
    ]
    table = ("<table><tr><th>Board</th><th>Corners, by jig</th><th>Other holes</th><th>Cut-outs</th></tr>"
             + "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows) + "</table>")
    order = items([
        "First print the right frame, the jig, the drill guide and the depth stop. Try the frame on the printer with its tray before you cut anything.",
        "Mark the inside of every board in pencil: which board it is, where its top and its front are. Left and right are as seen from the front of the booth.",
        "Set the depth stop: push a 4 mm bit to the bottom of the setting hole in the jig, lower the stop onto the jig and tighten its screw. Try it on an offcut.",
        "Mark the holes, cut the windows and drill. Corners go through the jig, the rest through the drill guide with its notches on the pencil lines. If the front already carries the electronics, take them off first.",
        "Cover the boards with foil, and last of all glue the inserts in cold, on a drop of epoxy.",
        "Wear safety glasses and an FFP2 mask, because MDF dust irritates the lungs. Put an offcut under boards drilled right through, so that they do not splinter.",
    ], cls="steps")
    marks = "".join((
        key(JIG, JIG), "<span>blind 4 mm, with the jig</span>", key(NEW, NEW), "<span>blind 4 mm, measured</span>",
        key(JIG, "#fff"), "<span>through, with the jig</span>", key(NEW, "#fff"), "<span>through, measured</span>",
        key(OLD, OLD, False), "<span>for the screen, camera and Pi, blind, page 8</span>", key(OLD, "#fff", False), "<span>for the screen and camera, through, page 8</span>"))
    return f'''<div class="pg"><h1>Drilling, foil and cable plan</h1>
<p class="lead">The box is six boards of 9 mm MDF, cut to the sizes in the table. Each one is drawn from the inside of the box, because that is the side to drill from. The holes in the front, the sides and the top are blind, for glued-in M3 inserts, so no screw shows on the outside.</p>
<div class="cols"><div>{table}<h3 style="margin-top:3.5mm">Order of work</h3>{order}<h3 style="margin-top:2.5mm">Symbols</h3><div class="key">{marks}</div></div>
<div><img src="{PHOTO}" style="width:50mm;border-radius:2mm;margin:0 0 2mm" alt="">
<h3 style="margin-bottom:0">The jig on the corner of a board</h3><div data-image="plan-jig" style="width:66mm">{d.jig()}</div>
<h3 style="margin-bottom:0">Section through a blind hole</h3><div data-image="plan-section" style="width:85.6mm">{d.section()}</div></div></div>{foot(1)}</div>'''


def boards():
    front = card("Front", "seen from the inside of the box", d.front(), [
        f"Corners with the jig, letter {A}, with the depth stop.",
        "Two in the middle: <b>27</b> from the side edge, <b>220</b> from the bottom, through the drill guide, also with the depth stop.",
        "The grey holes and the openings carry the screen, the camera, the Raspberry Pi and the lamp controller. They are on page 8. They may sit up to 10 mm higher: the new holes stay clear of them."])
    back = card("Back", "seen from the inside of the box", d.back(), [
        f"Corners with the jig, letter {A}, right through, no depth stop.",
        "Circle <b>Ø60</b> in the middle of the width, <b>325</b> from the bottom, and two holes <b>39</b> from its centre.",
        "Circle <b>Ø35</b> for the finger that switches the printer on: <b>178</b> from the left, <b>108</b> from the bottom.",
        "Notch <b>12 × 30</b> at the bottom edge, centre <b>44</b> from the left. Smooth its edge."])
    left = card("Left side", "from the inside, front of the booth on the left", d.left(), [
        f"Corners with the jig, letter {B}. All holes with the depth stop.",
        "Window <b>148 × 46</b>: <b>41.5</b> from the front, <b>10.5</b> from the back, <b>28.5</b> from the bottom. Corners with a 10 mm bit, then the jigsaw.",
        "Corner block: <b>18</b> from the front, <b>220</b> from the bottom. Clip: <b>19</b> from the front, <b>110</b> from the bottom.",
        "Straps: <b>64</b> from the front and the back, <b>190</b> and <b>250</b> from the bottom."])
    right = card("Right side", "from the inside, front of the booth on the right", d.right(), [
        f"Corners with the jig, letter {B}. All holes with the depth stop.",
        "Window <b>148 × 46</b>, same as in the left side.",
        "Corner block: <b>18</b> from the front, <b>220</b> from the bottom. Pocket: <b>90</b> and <b>140</b> from the front, <b>83</b> from the bottom.",
        "Reels: <b>55</b> from the front and the back, <b>150</b> from the bottom. Comb: <b>59</b> and <b>125</b> from the front, <b>210</b> from the bottom."])
    bottom = card("Bottom", "seen from above, from the inside of the box", d.bottom(), [
        f"Everything right through. Corners with the jig, letter {C}, no depth stop.",
        "Printer rails: <b>62</b> from the left and <b>83</b> from the right edge, <b>34</b> from the front and <b>25.5</b> from the back.",
        "Rope to the table: two <b>6 mm</b> holes, <b>110</b> from the left and the right, <b>60</b> from the back. Smooth their edges with sandpaper."])
    top = card("Top", "seen from below, from the inside of the box", d.top(), [
        f"Corners with the jig, letter {C}, with the depth stop.",
        "Clips: <b>90</b> from the left and the right edge, <b>75</b> from the back, also with the depth stop.",
        "Once assembled, the top and the bottom stick out by 1 mm at the front and the back, because the MDF is 9 mm and the Fusion model assumed 10."])
    return pair(front, back, 2) + pair(left, right, 3) + pair(bottom, top, 4)


def foil():
    prepare = items([
        "Drill and cut everything first, then cover.",
        "Break the edges of the boards with 180 grit paper, vacuum and prime the MDF, above all at the edges. Without primer the foil comes off in time.",
        "Every piece has 2 cm to spare on each side, to fold inwards.",
        "The grain runs along the roll. On the front, the sides and the back, set it upright."], cls="steps")
    cover = items([
        "Peel the backing paper off 10 cm at a time and smooth the foil with a soft cloth from the middle to the sides. Prick a bubble with a pin.",
        "Cut the corners of the overlap at 45 degrees and fold the edges to the inside.",
        "In the windows, cut the foil crosswise and fold it inwards. Open the covered holes with a knife, on the inside as well, before you glue the inserts in.",
        "Colour the edges of the circles and of the notch in the back board with a black marker, so that no bare MDF shows."], cls="steps", start=5)
    return f'''<div class="pg"><header><h2>Foil: Vénilia 56180 Peartree Medium</h2><p>a 2 m × 67.5 cm roll laid out flat</p></header><div data-image="plan-foil">{d.foil()}</div>
<div class="side"><div><h3>Preparation</h3>{prepare}</div><div><h3>Covering</h3>{cover}</div></div>{foot(5)}</div>'''


def wiring():
    rows = [
        ("230 V of the strip", "notch in the back, clamp on the rail, power strip", "as it is", "outside; leave 20 cm inside, after the clamp"),
        ("24 V printer, 5 V Pi", "clip on the left side, clips under the top", "as they are", "coiled and strapped next to the strip, never behind the printer"),
        ("HDMI", "comb, rear reel, screen", "0.5 m to 1 m", "reel: 2 turns under the hooks take 0.4 m, 4 turns at most"),
        ("Camera USB", "comb, front reel, camera", "as it is", "reel: 0.8 m under the hooks, about 2.7 m at most"),
        ("Screen, Pico, printer USB", "comb; the Pico's also runs under the top", "0.5 m", "the printer needs a flat angled USB-C plug: there are only 11 mm beside it"),
    ]
    table = ('<table style="margin-top:1mm;font-size:8.5pt"><tr><th>Cable</th><th>Route in the box</th><th>Best length</th><th>Where the spare goes</th></tr>'
             + "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows) + "</table>")
    return f'''<div class="pg"><header><h2>Cables</h2><p>parts placed as in the model, cables drawn schematically</p></header><div data-image="plan-cables"><div style="zoom:.85;margin-left:14mm">{cables.figure()}</div></div>
{table}{foot(6)}</div>'''


def printing():
    load = items([
        "Open the outer cover of the tray, then the inner one. If there is an adapter for the small L size inside, take it out.",
        "Put in at most 18 sheets, glossy side up. Do not touch that side or the springs of the tray.",
        "Close the inner cover until it clicks. The outer one stays open.",
        "The front cover of the printer has to be open. Push the tray through the right window as far as it goes."], cls="steps")
    run = items([
        "The sheet slides out on the left a few times and goes back in. Do not touch it, and put nothing next to the tunnel.",
        "The finished photo comes out onto the tray and should stick out of the frame by about 8 cm. Take the photos away as you go: the tray holds 18 at most.",
        "When the paper runs out, pull the tray out with the printer still on, add sheets and push it back in.",
        "Turn off auto power-off in the printer's settings."], "ul", "steps")
    ink = items([
        "An RP-108 set has two ink cassettes for 108 sheets, so one lasts for about 54 photos.",
        "The ink is changed from behind. Pull the plug out of the wall, undo the four knobs, take the back board off and open the door on the side of the printer.",
        "Before a bigger party, start with a fresh ink cassette."], "ul", "steps")
    return f'''<div class="pg"><header><h2>Paper and ink</h2><p>section through the windows, seen from the front of the booth</p></header><div data-image="plan-paper">{paper.figure()}</div>
<div class="tri"><div><h3>1. Paper into the tray</h3>{load}</div><div><h3>2 and 3. While printing</h3>{run}</div><div><h3>Ink</h3>{ink}</div></div>{foot(7)}</div>'''


def bare_front():
    rows, last = [], None
    for n, purpose, u, v, through in d.old_front_holes():
        first = "" if purpose == last else purpose
        rows.append(f"<tr><td>{n}</td><td>{first}</td><td>{num(u)}</td><td>{num(v)}</td><td>{'through' if through else 'blind, insert'}</td></tr>")
        last = purpose
    table = ("<table><tr><th>No.</th><th>What it holds</th><th>From the left</th><th>From the bottom</th><th>Ø4 mm</th></tr>" + "".join(rows) + "</table>")
    notes = items([
        "Only for a front board that starts as a plain sheet. If yours already has these openings and holes, skip this page.",
        "Cut the openings with a jigsaw, from a 10 mm hole in every corner. Work closely at the bottom edge of the screen: the bezel covers it by only 3 mm there.",
        "Drill holes 1 to 10 right through, from the inside, on an offcut. Holes 11 and 12 are blind: use the depth stop, as for the grey ones from page 2.",
        "In the Fusion file all of this sits 10 mm higher. Here it is as on the finished booth. Both fit, but keep to one of them for the openings and all twelve holes."], cls="steps")
    return f'''<div class="pg"><header><h2>Front board from a plain sheet</h2><p>seen from the inside of the box</p></header>
<div class="cols" style="grid-template-columns:154mm 1fr"><div data-image="plan-front-from-a-plain-sheet" style="display:grid;justify-items:center">{d.bare_front().svg()}</div><div>{table}<div style="margin-top:4mm">{notes}</div></div></div>{foot(8)}</div>'''


if __name__ == "__main__":
    body = overview() + boards() + foil() + wiring() + printing() + bare_front()
    (HERE / "plan.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><title>Photobooth: drilling, foil and cable plan</title>'
        f"<style>{CSS}</style><body>{body}</body></html>")
    print("plan.html written")
