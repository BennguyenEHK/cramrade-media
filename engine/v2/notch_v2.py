"""Engine v2: Notch in a dark pixel line-art room, voiceover, word-by-word captions, lo-fi bed.

    python engine/v2/notch_v2.py SHOTS.json OUT.mp4 [--sheet SHEET.png] [--bed BED.mp3]

SHOTS.json: {"voice": "path.mp3", "words": "path.json" (list of {text,start,end}),
             "emphasis": {"word": "blue"|"amber"}, "shots": [{"t": start_s, "set": ..., "pose": ...,
             "props": [...], "cam": {"z": [z0, z1], "c": [x, y]}}, ...], "end_t": seconds}

Everything is drawn on a 270x480 pixel canvas and scaled 4x with nearest-neighbour, so the whole frame
reads as pixel art. Captions are drawn at full resolution on top. Colours follow the brand rule:
the room is white line-art on near-black; only Notch (blue) and exam day (amber) carry colour.
"""
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.dirname(HERE)
sys.path.insert(0, ENGINE)
import render as R  # noqa: E402  (sprites, fonts, ffmpeg path)

PW, PH, S = 270, 480, 4
W, H, FPS = PW * S, PH * S, 30
BG = (6, 8, 18)
LINE = (138, 146, 180)
LINE_DIM = (60, 66, 96)
LINE_HI = (205, 210, 232)
BLUE, BLUE_SOFT, AMBER, TEXT = R.BLUE, R.BLUE_SOFT, R.AMBER, R.TEXT
GOOD = (34, 197, 94)

# ---------------- Notch: extra poses on top of the app's sprite ----------------
R._ARMS.update({
    'sad':   [(2, 12), (2, 13), (2, 14), (17, 12), (17, 13), (17, 14)],
    'study': [(3, 13), (4, 14), (5, 15), (16, 13), (15, 14), (14, 15)],
    'no':    [(2, 9), (1, 8), (1, 7), (17, 9), (18, 8), (18, 7)],
    'wake':  [(2, 12), (2, 13), (2, 14), (17, 10), (18, 9), (18, 8), (19, 7)],
})
R._FACE.update({
    'sad':   [(8, 9), (11, 9), (8, 12), (9, 11), (10, 11), (11, 12)],
    'study': [(8, 10), (9, 10), (11, 10), (12, 10), (9, 12), (10, 12)],
    'no':    [(8, 8), (8, 9), (11, 8), (11, 9), (9, 12), (10, 12)],
    'wake':  [(8, 9), (9, 9), (11, 9), (12, 9), (9, 12), (10, 12), (9, 13), (10, 13)],
})
POSES = {p: R._notch_cells(p) for p in R._ARMS}
BLINK = {p: [c for c in POSES[p] if not (c[2] == TEXT and c[1] <= 9)] +
         [(x, 9, TEXT) for x, y, col in POSES[p] if col == TEXT and y in (7, 8) and x in (8, 9, 11, 12)]
         for p in POSES}


def draw_notch(img, pose, cx, by, cell=3, t=0.0, blink=False, squash=0.0):
    """Notch centred at cx with feet at by, on the pixel canvas."""
    d = ImageDraw.Draw(img)
    cs = (BLINK if blink else POSES)[pose]
    sy = 1.0 - squash
    bob = int(round(math.sin(t * 2 * math.pi * 0.9) * 1.2))
    for x, y, col in cs:
        px = cx + (x - 10) * cell
        py = by - int((20 - y) * cell * sy) + bob
        d.rectangle([px, py, px + cell - 1, py + max(1, int(cell * sy)) - 1], fill=col)


# ---------------- pixel line-art helpers ----------------

def rect(d, box, col=LINE, w=1):
    d.rectangle(box, outline=col, width=w)


def set_room(d, t, morning=False, oy=-52):
    def Y(v):
        return v + oy
    d.line([0, Y(372), PW, Y(372)], fill=LINE, width=1)
    rect(d, [24, Y(60), 104, Y(150)])
    d.line([64, Y(60), 64, Y(150)], fill=LINE_DIM)
    d.line([24, Y(105), 104, Y(105)], fill=LINE_DIM)
    if morning:
        for a in range(0, 360, 45):
            r1, r2 = 13, 18
            d.line([84 + math.cos(math.radians(a)) * r1, Y(82) + math.sin(math.radians(a)) * r1,
                    84 + math.cos(math.radians(a)) * r2, Y(82) + math.sin(math.radians(a)) * r2], fill=LINE_HI)
        d.ellipse([76, Y(74), 92, Y(90)], outline=LINE_HI)
    else:
        d.ellipse([78, Y(70), 94, Y(86)], outline=LINE_HI)
        d.ellipse([83, Y(68), 99, Y(84)], fill=BG)
        for sx, sy in ((36, 74), (48, 128), (90, 132), (40, 96)):
            d.point((sx, Y(sy)), fill=LINE_HI)
    d.line([160, Y(120), 250, Y(120)], fill=LINE)
    xs = 164
    for wd, ht in ((8, 26), (6, 20), (10, 30), (7, 24), (9, 28), (6, 18)):
        rect(d, [xs, Y(120 - ht), xs + wd, Y(120)])
        xs += wd + 2
    d.line([110, Y(300), 262, Y(300)], fill=LINE, width=2)
    d.line([118, Y(300), 118, Y(372)], fill=LINE)
    d.line([254, Y(300), 254, Y(372)], fill=LINE)
    d.line([240, Y(300), 240, Y(262)], fill=LINE)
    d.line([240, Y(262), 228, Y(248)], fill=LINE)
    d.polygon([(220, Y(244)), (236, Y(244)), (242, Y(256)), (214, Y(256))], outline=LINE_HI)
    rect(d, [150, Y(160), 210, Y(210)])
    d.line([150, Y(170), 210, Y(170)], fill=LINE)
    for i in range(1, 4):
        d.line([150 + i * 15, Y(170), 150 + i * 15, Y(210)], fill=LINE_DIM)
    d.line([150, Y(190), 210, Y(190)], fill=LINE_DIM)


def prop_books(d, x, y):
    for i, (wd, col) in enumerate(((44, LINE_HI), (38, LINE), (46, LINE_HI))):
        rect(d, [x - wd // 2, y - 8 * (i + 1), x + wd // 2, y - 8 * i], col)


def prop_clock(d, x, y, t, spin=False):
    d.ellipse([x - 16, y - 16, x + 16, y + 16], outline=LINE_HI)
    a = (t * 540 if spin else 60) % 360
    d.line([x, y, x + 12 * math.sin(math.radians(a)), y - 12 * math.cos(math.radians(a))], fill=BLUE)
    d.line([x, y, x + 7 * math.sin(math.radians(a / 12 + 90)), y - 7 * math.cos(math.radians(a / 12 + 90))], fill=LINE_HI)


def prop_bubble(d, x, y, t, fade=0.0, glow=False):
    """Thought bubble with note lines that dissolve as fade goes 0 -> 1."""
    d.ellipse([x - 6, y + 46, x + 2, y + 54], outline=LINE)
    d.ellipse([x + 4, y + 34, x + 16, y + 46], outline=LINE)
    rect(d, [x - 10, y - 46, x + 100, y + 30], LINE_HI)
    rng = np.random.default_rng(7)
    for row in range(5):
        for col in range(18):
            if rng.random() < fade * 1.15:
                continue
            px, py = x + 2 + col * 5, y - 36 + row * 13
            d.rectangle([px, py, px + 3, py + 2], fill=(BLUE if glow else LINE))


def prop_brain(d, x, y, t, lit=False, leak=0.0):
    col = BLUE if lit else LINE_HI
    d.ellipse([x - 34, y - 26, x + 34, y + 26], outline=col)
    d.line([x, y - 26, x, y + 26], fill=col)
    for k in range(-1, 2):
        d.arc([x - 28, y - 10 + k * 12, x - 6, y + 4 + k * 12], 200, 340, fill=col)
        d.arc([x + 6, y - 10 + k * 12, x + 28, y + 4 + k * 12], 200, 340, fill=col)
    if leak > 0:  # little note squares floating out the top and fading
        for i in range(5):
            ph = (leak * 1.4 + i * 0.21) % 1.0
            px = x - 26 + i * 13
            py = y - 30 - ph * 70
            shade = int(205 * (1 - ph))
            d.rectangle([px, py, px + 5, py + 4], outline=(shade, shade, min(255, shade + 20)))


def prop_calendar(d, t, ticks=(), exam=False, glow3=False):
    """Big 7x2 calendar card. ticks = day indices (0-based) with a blue tick; day 13 = exam."""
    x0, y0, cw, ch = 30, 96, 30, 42
    rect(d, [x0 - 6, y0 - 34, x0 + cw * 7 + 6, y0 + ch * 2 + 8], LINE_HI)
    for i in range(14):
        cx, cy = x0 + (i % 7) * cw, y0 + (i // 7) * ch
        rect(d, [cx, cy, cx + cw - 3, cy + ch - 3], LINE_DIM)
        if i == 13:
            d.rectangle([cx + 4, cy + 8, cx + cw - 7, cy + ch - 7], fill=AMBER if exam else LINE_DIM)
    for i in ticks:
        cx, cy = x0 + (i % 7) * cw, y0 + (i // 7) * ch
        colr = BLUE
        if glow3:
            colr = (170, 190, 255) if int(t * 6) % 2 else BLUE
        d.line([cx + 7, cy + 18, cx + 12, cy + 24, cx + 22, cy + 8], fill=colr, width=2)
        d.text((cx + 4, cy + 27), '10m', font=pix_font(8), fill=LINE_HI)


SETS = {}
_pf = {}


def pix_font(size):
    if size not in _pf:
        _pf[size] = ImageFont.truetype(os.path.join(ENGINE, 'assets', 'fonts', 'Monocraft.ttf'), size)
    return _pf[size]



def shot_desk_night(d, img, t, lt, s):
    set_room(d, t)
    prop_books(d, 150, 248)
    prop_clock(d, 232, 150, lt, spin=True)
    draw_notch(img, 'study', 186, 248, 4, t)


def shot_morning(d, img, t, lt, s):
    set_room(d, t, morning=True)
    prop_books(d, 150, 248)
    draw_notch(img, 'wake', 186, 248, 4, t, squash=max(0, 0.15 - lt * 0.4))


def shot_gone(d, img, t, lt, s):
    prop_bubble(d, 82, 100, t, fade=min(1, max(0, (lt - 0.25) / 1.0)))
    draw_notch(img, 'sad', 135, 318, 5, t)


def shot_not_you(d, img, t, lt, s):
    d.line([0, 320, PW, 320], fill=LINE)
    draw_notch(img, 'no', 135, 320, 6, t)


def shot_brain_leak(d, img, t, lt, s):
    prop_brain(d, 150, 130, t, leak=lt / 3.0)
    draw_notch(img, 'point', 82, 318, 5, t)


def shot_fix(d, img, t, lt, s):
    d.line([0, 320, PW, 320], fill=LINE)
    draw_notch(img, 'cheer', 135, 320, 6, t, squash=max(0, 0.2 - lt * 0.6))


def _cal(ticks, exam=False, glow3=False, pose='point'):
    def f(d, img, t, lt, s):
        prop_calendar(d, t, ticks, exam, glow3)
        draw_notch(img, pose, 200, 318, 4, t)
    return f


def shot_sticks(d, img, t, lt, s):
    prop_calendar(d, t, (0, 2, 7), glow3=True)
    prop_brain(d, 82, 275, t, lit=True)
    draw_notch(img, 'cheer', 205, 318, 4, t)


def shot_exam(d, img, t, lt, s):
    prop_calendar(d, t, (0, 2, 7), exam=True)
    d.text((196, 196), 'EXAM', font=pix_font(10), fill=AMBER)
    draw_notch(img, 'point', 120, 318, 4, t)


def shot_end(d, img, t, lt, s):
    draw_notch(img, 'hello', 135, 250, 6, t)


SETS.update({'desk_night': shot_desk_night, 'morning': shot_morning, 'gone': shot_gone,
             'not_you': shot_not_you, 'brain_leak': shot_brain_leak, 'fix': shot_fix,
             'cal_1': _cal((0,)), 'cal_2': _cal((0, 2)), 'cal_3': _cal((0, 2, 7)),
             'sticks': shot_sticks, 'exam': shot_exam, 'end': shot_end})


# ---------------- sets added 2026-10-30 (launch series: "Notch explains") ----------------

def label(d, xy, txt, size=10, col=LINE_HI, anchor='mm'):
    d.text(xy, txt, font=pix_font(size), fill=col, anchor=anchor)


def floor(d, y=318):
    d.line([0, y, PW, y], fill=LINE)


def shot_reread(d, img, t, lt, s):
    """Notch re-reading the same notes; a counter ticks x1..x4."""
    set_room(d, t)
    prop_books(d, 150, 248)
    n = min(4, 1 + int(lt / 0.45))
    label(d, (60, 205), f'x{n}', 18, BLUE)
    draw_notch(img, 'study', 186, 248, 4, t)


def shot_familiar(d, img, t, lt, s):
    """Thought bubble full of notes that all glow 'familiar'."""
    prop_bubble(d, 82, 100, t, fade=0.0, glow=True)
    draw_notch(img, 'think', 135, 318, 5, t)


def _bars(both):
    def f(d, img, t, lt, s):
        k = ease(min(1.0, lt / 0.7))
        base, h = 262, 150
        floor(d, base)
        x1, x2 = 38, 118
        h1 = int(h * 0.40 * k)
        d.rectangle([x1, base - h1, x1 + 56, base], outline=LINE_HI, fill=LINE_DIM)
        label(d, (x1 + 28, base - h1 - 12), '40%', 14, LINE_HI)
        label(d, (x1 + 28, base + 14), 'RE-READ', 9)
        if both:
            k2 = ease(min(1.0, max(0.0, lt - 0.3) / 0.7))
            h2 = int(h * 0.61 * k2)
            d.rectangle([x2, base - h2, x2 + 56, base], fill=BLUE)
            if k2 > 0.05:
                label(d, (x2 + 28, base - h2 - 12), '61%', 14, BLUE)
            label(d, (x2 + 28, base + 14), 'QUIZZED', 9)
        label(d, (135, 62), '1 WEEK LATER', 11)
        draw_notch(img, 'point', 232, 318, 3, t)
    return f


def shot_workout(d, img, t, lt, s):
    """Notch lifting a pixel dumbbell: recall is the workout."""
    floor(d)
    up = int(abs(math.sin(lt * 2.4)) * 10)
    y = 196 - up
    d.line([86, y, 184, y], fill=LINE_HI, width=3)
    for x in (86, 96, 174, 184):
        d.rectangle([x - 3, y - 12, x + 3, y + 12], fill=LINE_HI)
    draw_notch(img, 'cheer', 135, 318, 5, t)


def shot_watching(d, img, t, lt, s):
    """Notch slumped in front of a screen: re-reading is just watching."""
    floor(d)
    rect(d, [70, 92, 200, 182], LINE_HI, 2)
    d.polygon([(124, 118), (124, 156), (152, 137)], outline=LINE_HI)
    d.line([135, 182, 135, 200], fill=LINE)
    d.line([110, 200, 160, 200], fill=LINE)
    draw_notch(img, 'sad', 135, 318, 4, t)


def shot_recall(d, img, t, lt, s):
    """Closed book, a blue question mark, Notch thinking hard."""
    floor(d)
    rect(d, [40, 230, 104, 246], LINE_HI)
    d.line([40, 238, 104, 238], fill=LINE_DIM)
    label(d, (150, 110), '?', 56, BLUE)
    draw_notch(img, 'think', 185, 318, 5, t)


def _timeline(d, t, lt, days=20, upto=99, show_gap=False, exam_at=None, title=None):
    """Days strip from today to exam; review days filled blue (Cramrade-style spacing)."""
    exam_at = days if exam_at is None else exam_at
    cell, gap = (11, 1) if days >= 20 else (20, 2)  # short countdowns get bigger cells
    x0, y0 = 9, 150
    for i in range(days + 1):
        x = x0 + i * (cell + gap)
        rect(d, [x, y0, x + cell - 1, y0 + 22], LINE_DIM)
    marks = review_days(exam_at)
    for n, i in enumerate(marks[:upto]):
        x = x0 + i * (cell + gap)
        d.rectangle([x + 1, y0 + 1, x + cell - 2, y0 + 21], fill=BLUE)
    xe = x0 + exam_at * (cell + gap)
    d.rectangle([xe + 1, y0 + 1, xe + cell - 2, y0 + 21], fill=AMBER)
    label(d, (x0 + 6, y0 + 36), 'TODAY', 8, LINE_HI, 'lm')
    label(d, (xe + cell, y0 - 12), 'EXAM', 8, AMBER, 'rm')
    if show_gap:  # bracket over the first gap
        a, b = x0 + marks[0] * (cell + gap) + 5, x0 + marks[1] * (cell + gap) + 5
        d.line([a, y0 - 8, a, y0 - 4, b, y0 - 4, b, y0 - 8], fill=LINE_HI)
        label(d, ((a + b) // 2, y0 - 18), f'{marks[1] - marks[0]} DAYS', 9)
    if title:
        label(d, (135, 96), title, 14)


def review_days(exam_at):
    """Same rule as the app: next gap = ~20% of days left (max 14), daily in the final week."""
    out, day = [0], 0
    while True:
        left = exam_at - day
        if left <= 1:
            break
        step = 1 if left <= 7 else min(14, max(1, round(left * 0.2)))
        day += step
        if day >= exam_at:
            break
        out.append(day)
    return out


def _tl(upto=99, show_gap=False, title=None, pose='point', days=20):
    def f(d, img, t, lt, s):
        n = upto if upto < 99 else min(99, 1 + int(lt / 0.18))
        _timeline(d, t, lt, days=days, upto=n, show_gap=show_gap, title=title)
        draw_notch(img, pose, 135, 318, 4, t)
    return f


def shot_move_date(d, img, t, lt, s):
    """The exam date slides earlier and the review days re-space themselves."""
    k = ease(min(1.0, max(0.0, lt - 0.3) / 0.8))
    exam_at = round(20 - 4 * k)
    _timeline(d, t, lt, exam_at=exam_at, title='MOVE THE DATE')
    draw_notch(img, 'cheer', 135, 318, 4, t)


def shot_people(d, img, t, lt, s):
    """A crowd of tiny figures filling in: 1,350+ people tested."""
    n = int(min(1.0, lt / 1.2) * 180)
    for i in range(n):
        x, y = 22 + (i % 20) * 11, 70 + (i // 20) * 16
        d.rectangle([x + 2, y, x + 5, y + 3], fill=LINE_HI)
        d.rectangle([x + 1, y + 5, x + 6, y + 11], fill=LINE)
    label(d, (135, 228), '1,350+ PEOPLE', 14, BLUE)
    draw_notch(img, 'point', 135, 318, 3, t)


def shot_fifth(d, img, t, lt, s):
    """Time left as a bar split in five; the first fifth lights up."""
    x0, y0, w = 25, 140, 220
    rect(d, [x0, y0, x0 + w, y0 + 26], LINE_HI)
    for i in range(1, 5):
        d.line([x0 + i * w // 5, y0, x0 + i * w // 5, y0 + 26], fill=LINE_DIM)
    if lt > 0.3:
        d.rectangle([x0 + 2, y0 + 2, x0 + w // 5 - 2, y0 + 24], fill=BLUE)
    label(d, (x0, y0 - 14), 'TIME LEFT', 9, LINE_HI, 'lm')
    label(d, (x0 + w // 10, y0 + 44), '1/5', 16, BLUE)
    label(d, (x0 + w, y0 + 44), '= NEXT GAP', 9, LINE_HI, 'rm')
    draw_notch(img, 'think', 135, 318, 4, t)


def friend(d, x, by, t, nod=False, phase=0.0):
    """A plain line-art classmate (only Notch gets colour)."""
    dy = int(abs(math.sin((t + phase) * 5)) * 3) if nod else 0
    d.ellipse([x - 9, by - 62 + dy, x + 9, by - 44 + dy], outline=LINE_HI)
    rect(d, [x - 12, by - 40, x + 12, by], LINE)


def shot_group_read(d, img, t, lt, s):
    """One person reads slides aloud, the others nod along."""
    floor(d)
    rect(d, [60, 70, 210, 150], LINE_HI, 2)
    for r in range(4):
        d.line([74, 88 + r * 15, 196 - (r % 2) * 30, 88 + r * 15], fill=LINE_DIM, width=2)
    friend(d, 50, 318, t, nod=True)
    friend(d, 220, 318, t, nod=True, phase=0.4)
    friend(d, 95, 318, t)
    draw_notch(img, 'study', 165, 318, 4, t)


def shot_group_forget(d, img, t, lt, s):
    """Their thought bubbles dissolve: nobody remembers."""
    floor(d)
    fade = min(1.0, max(0.0, (lt - 0.2) / 0.9))
    for x in (22, 152):
        prop_bubble(d, x, 120, t, fade=fade)
    friend(d, 60, 318, t)
    friend(d, 215, 318, t)
    draw_notch(img, 'sad', 135, 318, 4, t)


def shot_quiz_each(d, img, t, lt, s):
    """Classmates firing questions at each other against a ticking clock."""
    floor(d)
    prop_clock(d, 135, s.get('clock_y', 80), lt, spin=True)
    for x, ph in ((50, 0.0), (220, 0.5)):
        if int((t + ph) * 2) % 2 == 0:
            label(d, (x, 190), '?', 28, BLUE)
        friend(d, x, 318, t)
    draw_notch(img, 'point', 135, 318, 4, t)


def shot_misses(d, img, t, lt, s):
    """Answer list: ticks in green, one miss in red, arrow 'study next'."""
    rows = [('Q1', True), ('Q2', True), ('Q3', False), ('Q4', True)]
    for i, (q, ok) in enumerate(rows):
        if lt < 0.15 + i * 0.2:
            break
        y = 80 + i * 34
        rect(d, [40, y, 230, y + 26], LINE_DIM)
        label(d, (54, y + 13), q, 10, LINE_HI, 'lm')
        if ok:
            d.line([200, y + 13, 206, y + 19, 218, y + 6], fill=GOOD, width=2)
        else:
            d.line([202, y + 6, 216, y + 20], fill=(239, 68, 68), width=2)
            d.line([216, y + 6, 202, y + 20], fill=(239, 68, 68), width=2)
            if lt > 1.2:
                label(d, (36, y + 13), '<', 14, BLUE, 'rm')
    if lt > 1.2:
        label(d, (135, 236), 'STUDY THIS NEXT', 11, BLUE)
    draw_notch(img, 'point', 135, 318, 3, t)


def shot_screen(d, img, t, lt, s):
    """Background for an app screenshot shot: Notch small, bottom left, pointing up at it."""
    floor(d, 320)
    draw_notch(img, s.get('pose', 'point'), 52, 318, 3, t)


SETS.update({'reread': shot_reread, 'familiar': shot_familiar, 'bars_1': _bars(False), 'bars_2': _bars(True),
             'workout': shot_workout, 'watching': shot_watching, 'recall': shot_recall,
             'days_20': _tl(1, title='20 DAYS LEFT', pose='think'), 'gap_4': _tl(2, show_gap=True),
             'gaps_shrink': _tl(), 'move_date': shot_move_date, 'people': shot_people, 'fifth': shot_fifth,
             'group_read': shot_group_read, 'group_forget': shot_group_forget, 'quiz_each': shot_quiz_each,
             'misses': shot_misses, 'screen': shot_screen})


# ---------------- sets added 2026-11-29 (W49: finals season) ----------------

def shot_three_exams(d, img, t, lt, s):
    """Three exams in one week as three countdown rows; the closest one lights up as 'first'."""
    for i, (name, left) in enumerate((('BIO', 2), ('CHEM', 4), ('HIST', 6))):
        y = 132 + i * 44
        label(d, (12, y + 10), name, 10, LINE_HI, 'lm')
        for k in range(7):
            x = 62 + k * 28
            if k == left:
                d.rectangle([x, y, x + 22, y + 20], fill=AMBER)
            elif k < left:
                lit = i == 0 and lt > 0.8
                d.rectangle([x, y, x + 22, y + 20], fill=BLUE if lit else None, outline=LINE_DIM)
        if i == 0 and lt > 0.8:
            label(d, (62 + left * 28 + 30, y + 10), '1ST', 10, BLUE, 'lm')
    draw_notch(img, 'think', 135, 318, 4, t)


def shot_mock_day(d, img, t, lt, s):
    """The last days before an exam: mock test two days out, review the day before, then exam day."""
    days = (('MOCK', BLUE), ('REVIEW', None), ('EXAM', AMBER))
    for i, (txt, col) in enumerate(days):
        if lt < 0.2 + i * 0.45:
            break
        x = 24 + i * 78
        d.rectangle([x, 150, x + 64, 214], fill=col, outline=col or BLUE, width=3)
        label(d, (x + 32, 228), txt, 10, AMBER if txt == 'EXAM' else LINE_HI)
        label(d, (x + 32, 136), ('-2 DAYS', '-1 DAY', 'DAY')[i], 8, LINE)
    draw_notch(img, 'point', 135, 318, 4, t)


def shot_chatbot(d, img, t, lt, s):
    """Your notes on the left, a chatbot's quiz on the right: one question isn't in your notes."""
    rect(d, [14, 138, 110, 254], LINE_HI)
    label(d, (62, 128), 'NOTES', 9)
    for r in range(6):
        d.line([24, 154 + r * 16, 100 - (r % 3) * 12, 154 + r * 16], fill=LINE, width=2)
    rect(d, [140, 138, 256, 254], LINE_HI)
    label(d, (198, 128), 'CHATBOT', 9)
    for r in range(4):
        if lt < 0.2 + r * 0.25 and not s.get('static'):
            break
        y = 154 + r * 24
        d.line([150, y, 228, y], fill=LINE, width=2)
        if r == 3:
            d.line([234, y - 6, 246, y + 6], fill=(239, 68, 68), width=2)
            d.line([246, y - 6, 234, y + 6], fill=(239, 68, 68), width=2)
        else:
            d.line([234, y, 238, y + 4, 246, y - 5], fill=GOOD, width=2)
    draw_notch(img, 'think', 135, 318, 3, t)


SETS.update({'days_10': _tl(1, pose='think', days=10), 'gap_2_10': _tl(2, show_gap=True, days=10),
             'gaps_10': _tl(days=10), 'three_exams': shot_three_exams, 'mock_day': shot_mock_day,
             'chatbot': shot_chatbot})


# ---------------- sets added 2026-12-06 (W50) ----------------

def shot_blurt(d, img, t, lt, s):
    """Blank page; lines get scribbled from memory, fast (the 'blurt')."""
    rect(d, [40, 140, 175, 300], LINE_HI, 2)
    label(d, (107, 130), 'FROM MEMORY', 9)
    n = 7 if s.get('static') else min(7, int(lt / 0.25))
    for r in range(n):
        d.line([52, 158 + r * 19, 160 - (r * 37) % 50, 158 + r * 19], fill=LINE, width=2)
    draw_notch(img, 'study', 215, 318, 4, t)


def shot_blurt_check(d, img, t, lt, s):
    """The page next to the notes: missing lines get blue marks (the study list)."""
    for x, title in ((22, 'MEMORY'), (146, 'NOTES')):
        rect(d, [x, 100, x + 102, 260], LINE_HI, 2)
        label(d, (x + 51, 90), title, 9)
    for r in range(7):
        y = 116 + r * 20
        d.line([156, y, 236 - (r * 23) % 30, y], fill=LINE, width=2)
        miss = r in (2, 5)
        if not miss:
            d.line([32, y, 112 - (r * 23) % 30, y], fill=LINE, width=2)
        elif lt > 0.6:
            d.rectangle([150, y - 6, 242, y + 6], outline=BLUE, width=2)
    draw_notch(img, 'point', 135, 318, 3, t)


def shot_even_plan(d, img, t, lt, s):
    """A plan made forwards: the same gap every time, nothing near the exam; the exam block jumps earlier."""
    cell, gap, x0, y0 = 11, 1, 9, 150
    exam_at = 20 if lt < 0.5 else 14
    for i in range(21):
        rect(d, [x0 + i * 12, y0, x0 + i * 12 + cell - 1, y0 + 22], LINE_DIM)
    for i in range(0, 21, 4):
        if i != exam_at:
            d.rectangle([x0 + i * 12 + 1, y0 + 1, x0 + i * 12 + cell - 2, y0 + 21], fill=BLUE)
    xe = x0 + exam_at * 12
    d.rectangle([xe + 1, y0 + 1, xe + cell - 2, y0 + 21], fill=AMBER)
    label(d, (xe + cell, y0 - 12), 'EXAM', 8, AMBER, 'rm')
    label(d, (135, 96), 'PLANNED FORWARDS', 12)
    draw_notch(img, 'sad', 135, 318, 4, t)


def _topic_rows(mixed):
    def f(d, img, t, lt, s):
        seq = 'ABCBACCAB' if mixed else 'AAABBBCCC'
        label(d, (135, 150), 'MIXED' if mixed else 'ONE AT A TIME', 13, BLUE if mixed else LINE_HI)
        for i, c in enumerate(seq):
            if lt < i * 0.12 and not s.get('static'):
                break
            x = 18 + i * 26
            d.rectangle([x, 175, x + 20, 199], fill=BLUE if c == 'A' else None, outline=BLUE if c != 'C' else LINE_HI, width=2)
            label(d, (x + 10, 187), c, 10, LINE_HI if c != 'A' else (14, 17, 36))
        draw_notch(img, 'cheer' if mixed else 'think', 135, 318, 4, t)
    return f


def shot_notes_go(d, img, t, lt, s):
    """A note page with a question mark over where it goes."""
    rect(d, [30, 130, 110, 240], LINE_HI, 2)
    for r in range(5):
        d.line([40, 148 + r * 18, 100 - (r % 2) * 20, 148 + r * 18], fill=LINE, width=2)
    k = ease(min(1.0, lt / 0.8))
    d.line([120, 185, 120 + int(60 * k), 185], fill=LINE_HI, width=2)
    if k >= 1:
        d.polygon([(180, 179), (180, 191), (188, 185)], fill=LINE_HI)
    label(d, (220, 185), '?', 44, BLUE)
    draw_notch(img, 'think', 135, 318, 4, t)


SETS.update({'blurt': shot_blurt, 'blurt_check': shot_blurt_check, 'even_plan': shot_even_plan,
             'blocked': _topic_rows(False), 'mixed': _topic_rows(True), 'notes_go': shot_notes_go})


# ---------------- real app screenshots on top of the pixel frame ----------------
_screens = {}


def draw_screen(im, s, lt):
    """Paste a real cramrade.app screenshot (engine/assets/screens/<file>) in the safe area, with a pixel frame,
    a short slide-in, and an optional pulsing highlight box given in screenshot pixels: s['screen']['hl']."""
    sc = s['screen']
    path = os.path.join(ENGINE, 'assets', 'screens', sc['file'])
    if path not in _screens:
        _screens[path] = Image.open(path).convert('RGB')
    src = _screens[path]
    if 'crop' in sc:
        src = src.crop(sc['crop'])
    maxw, maxh, top = 960, 820, 250
    k = min(maxw / src.width, maxh / src.height)
    k *= sc.get('zoom', 1.0) ** ease(min(1.0, lt / 2.5))
    w, h = int(src.width * k), int(src.height * k)
    shot = src.resize((w, h), Image.LANCZOS)
    a = ease(min(1.0, lt / 0.25))
    x = (W - w) // 2
    y = top + int((1 - a) * 60) + max(0, (maxh - h) // 2 - 40)
    vis = shot
    if h > maxh + 120:  # keep it out of the caption band
        vis = shot.crop((0, 0, w, maxh + 120))
    d = ImageDraw.Draw(im)
    d.rectangle([x - 14, y - 14, x + vis.width + 13, y + vis.height + 13], fill=(14, 17, 36))
    d.rectangle([x - 14, y - 14, x + vis.width + 13, y + vis.height + 13], outline=BLUE, width=6)
    im.paste(vis, (x, y))
    if 'hl' in sc and lt > 0.5:
        x0, y0, x1, y1 = sc['hl']
        on = int((lt - 0.5) * 3) % 2 == 0 or lt > 1.7
        if on:
            d.rectangle([x + x0 * k - 10, y + y0 * k - 10, x + x1 * k + 10, y + y1 * k + 10], outline=AMBER if sc.get('amber') else BLUE, width=8)


# ---------------- captions ----------------
_font_cache = {}


def draw_mark(d, mark, t):
    """Amber pixel ring (or arrow) on the canvas: the high-contrast 'look here' for the cover frame.
    mark = [x, y, r] for a ring, or [x, y, r, "arrow"] for an arrow pointing down at (x, y)."""
    x, y, r = mark[0], mark[1], mark[2]
    if len(mark) > 3 and mark[3] == 'arrow':
        bob = int(2 * math.sin(t * 8))
        d.line([x, y - r - 14 + bob, x, y - 4 + bob], fill=AMBER, width=2)
        d.polygon([(x - 5, y - 9 + bob), (x + 5, y - 9 + bob), (x, y - 2 + bob)], fill=AMBER)
        return
    rr = r + (1 if int(t * 6) % 2 else 0)
    d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=AMBER, width=2)


def draw_hook(im, hook, t):
    """On-screen hook text for the first seconds (also the cover/thumbnail frame).
    Placed below the platforms' top bar (y 250+) and far above the captions (y 1410).
    Words listed in hook['amber'] are drawn amber, the rest white, black outline, dark band behind."""
    lines = hook['text'].split('\n')[:3]
    amber = {w.lower() for w in hook.get('amber', [])}
    size = 84
    f = cap_font(size)
    while max(f.getlength(l) for l in lines) > W - 140 and size > 52:
        size -= 4
        f = cap_font(size)
    lh = int(size * 1.12)
    top = 250
    band = Image.new('RGBA', (W, len(lines) * lh + 60), (0, 0, 0, 150))
    im.paste(band, (0, top - 30), band)
    d = ImageDraw.Draw(im)
    for i, line in enumerate(lines):
        x = (W - f.getlength(line)) / 2
        y = top + i * lh
        for wd in line.split(' '):
            col = AMBER if wd.strip('.,?!:').lower() in amber else TEXT
            d.text((x, y), wd, font=f, fill=col, stroke_width=9, stroke_fill=(0, 0, 0))
            x += f.getlength(wd + ' ')


def cap_font(size):
    if size not in _font_cache:
        _font_cache[size] = ImageFont.truetype(os.path.join(ENGINE, 'assets', 'fonts', 'Monocraft-Bold.ttf'), size)
    return _font_cache[size]


def clean(w):
    return w.strip()


def draw_caption(im, word, age, colour, y=1410):
    pop = 1.0 + 0.18 * max(0.0, 1.0 - age / 0.09)
    size = int(132 * pop)
    f = cap_font(size)
    while f.getlength(word) > W - 120 and size > 70:
        size -= 6
        f = cap_font(size)
    d = ImageDraw.Draw(im)
    wlen = f.getlength(word)
    d.text(((W - wlen) / 2, y - size / 2), word, font=f, fill=colour, stroke_width=12, stroke_fill=(0, 0, 0))


# ---------------- audio: soft lo-fi bed + whooshes ----------------

def lofi(dur, sr=44100, seed=3):
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    out = np.zeros(n)
    bpm = 78
    beat = 60 / bpm
    chords = [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]]  # Fmaj7 Em7 Dm7 Cmaj7

    def hz(m):
        return 440 * 2 ** ((m - 69) / 12)

    def add(i, sig):
        j = min(n, i + len(sig))
        if j > i:
            out[i:j] += sig[:j - i]

    bar = beat * 4
    t_bar = np.arange(int(bar * sr)) / sr
    env = np.exp(-t_bar * 1.1) * (1 - np.exp(-t_bar * 40))
    for b in range(int(dur / bar) + 1):
        ch = chords[b % 4]
        sig = np.zeros_like(t_bar)
        for m in ch:
            f = hz(m)
            sig += (np.sin(2 * np.pi * f * t_bar) + 0.25 * np.sin(4 * np.pi * f * t_bar) + 0.08 * np.sin(6 * np.pi * f * t_bar))
        sig *= env * (1 + 0.08 * np.sin(2 * np.pi * 4.5 * t_bar)) * 0.05
        add(int(b * bar * sr), sig)
        bass = np.sin(2 * np.pi * hz(ch[0] - 12) * t_bar) * np.exp(-t_bar * 0.9) * 0.08
        add(int(b * bar * sr), bass)
    tk = np.arange(int(0.25 * sr)) / sr
    kick = np.sin(2 * np.pi * (55 + 70 * np.exp(-tk * 30)) * tk) * np.exp(-tk * 14) * 0.22
    hat = rng.normal(0, 1, int(0.05 * sr)) * np.exp(-np.arange(int(0.05 * sr)) / sr * 90) * 0.025
    snare = rng.normal(0, 1, int(0.18 * sr)) * np.exp(-np.arange(int(0.18 * sr)) / sr * 22) * 0.06
    nb = int(dur / beat) + 1
    for k in range(nb):
        i = int(k * beat * sr)
        if k % 4 in (0,) or (k % 8 == 6):
            add(i, kick)
        if k % 4 == 2:
            add(i, snare)
        add(i + int(beat * 0.5 * sr), hat)
        add(i, hat * 0.6)
    # vinyl crackle
    crack = (rng.random(n) < 0.0007) * rng.normal(0, 0.05, n)
    out += crack + rng.normal(0, 0.0025, n)
    # gentle low-pass
    k = 9
    out = np.convolve(out, np.ones(k) / k, mode='same')
    return out


def whoosh(sr=44100, dur=0.35, seed=1):
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    t = np.arange(n) / sr
    x = rng.normal(0, 1, n)
    x = np.convolve(x, np.ones(25) / 25, mode='same')
    envl = np.sin(np.pi * t / dur) ** 2
    return x * envl * 0.25


def build_audio(voice_path, shots, total, path, sr=44100, bed_file=None):
    tmp = path + '.voice.wav'
    subprocess.run([R.FFMPEG, '-y', '-loglevel', 'error', '-i', voice_path, '-ac', '1', '-ar', str(sr), tmp], check=True)
    with wave.open(tmp) as wf:
        v = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768
    os.remove(tmp)
    n = int(total * sr)
    voice = np.zeros(n)
    voice[:min(n, len(v))] = v[:n]
    # bed: --bed / spec "bed" / $CRAMRADE_BED (e.g. the Minimalist Winter bed, which must NOT be committed
    # here because of its licence), else our own "Base Camp" bed.
    bed_file = bed_file or os.environ.get('CRAMRADE_BED') or os.path.join(ENGINE, 'assets', 'music', 'cramrade-bed-base-camp.mp3')
    if os.path.exists(bed_file):  # Cramrade theme "Base Camp" (engine/v2/music.py), looped
        tmpb = path + '.bed.wav'
        subprocess.run([R.FFMPEG, '-y', '-loglevel', 'error', '-stream_loop', '-1', '-i', bed_file, '-t', str(total),
                        '-ac', '1', '-ar', str(sr), tmpb], check=True)
        with wave.open(tmpb) as wf:
            bed = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768
        os.remove(tmpb)
        bed = np.pad(bed, (0, max(0, n - len(bed))))[:n] * 2.2
    else:
        bed = lofi(total, sr)[:n]
    # duck the bed under the voice
    envv = np.convolve(np.abs(voice), np.ones(2205) / 2205, mode='same')
    duck = 1.0 - 0.55 * np.clip(envv / (envv.max() + 1e-9) * 3, 0, 1)
    mix = voice * 0.95 + bed * duck * 0.55
    for s in shots[1:]:
        i = int(max(0, s['t'] - 0.12) * sr)
        wsh = whoosh(sr, seed=int(s['t'] * 10))
        j = min(n, i + len(wsh))
        mix[i:j] += wsh[:j - i] * 0.35
    fade = int(0.6 * sr)
    mix[-fade:] *= np.linspace(1, 0, fade)
    mix = mix / max(1e-9, np.abs(mix).max()) * 0.92
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((mix * 32767).astype(np.int16).tobytes())


# ---------------- frame ----------------

def ease(x):
    return x * x * (3 - 2 * x)


def frame(spec, words, t):
    shots = spec['shots']
    idx = max(i for i, s in enumerate(shots) if s['t'] <= t)
    s = shots[idx]
    t_end = shots[idx + 1]['t'] if idx + 1 < len(shots) else spec['end_t']
    lt = t - s['t']
    canvas = Image.new('RGB', (PW, PH), BG)
    d = ImageDraw.Draw(canvas)
    SETS[s['set']](d, canvas, t, lt, s)
    hook = spec.get('hook') or {}
    if hook.get('mark') and t < hook.get('until', 2.6):
        draw_mark(d, hook['mark'], t)
    # camera: zoom z0->z1 around centre c, nearest-neighbour so pixels stay square
    z0, z1 = s.get('cam', {}).get('z', [1.0, 1.0])
    cx, cy = s.get('cam', {}).get('c', [PW / 2, PH / 2])
    k = ease(min(1.0, lt / max(0.3, t_end - s['t'])))
    z = z0 + (z1 - z0) * k
    if lt < 0.12:  # punch-in on every cut
        z *= 1.0 + 0.06 * (1 - lt / 0.12)
    cw, ch = PW / z, PH / z
    x0 = min(max(0, cx - cw / 2), PW - cw)
    y0 = min(max(0, cy - ch / 2), PH - ch)
    view = canvas.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch)))
    big = view.resize((W, H), Image.NEAREST)
    # glow: blur the bright blue pixels and add them back
    arr = np.asarray(big).astype(np.int16)
    mask = (arr[:, :, 2] > 200) & (arr[:, :, 0] < 160)
    if mask.any():
        small = Image.fromarray((mask * 255).astype(np.uint8)).resize((W // 8, H // 8), Image.BILINEAR)
        glow = np.asarray(small.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)).astype(np.float32) / 255
        arr = np.clip(arr + (glow[:, :, None] * np.array([40, 60, 160]) * 0.9), 0, 255)
    im = Image.fromarray(arr.astype(np.uint8))
    if s.get('screen'):
        draw_screen(im, s, lt)
    if hook.get('text') and t < hook.get('until', 2.6):
        draw_hook(im, hook, t)
    # caption
    spoken = [w for w in words if not w['text'].startswith('[')]
    cur = [w for w in spoken if w['start'] - 0.04 <= t < (w['end'] + 0.25)]
    if cur and s['set'] != 'end':
        w = cur[-1]
        txt = clean(w['text'])
        key = txt.strip('.,?!').lower()
        col = {'blue': BLUE, 'amber': AMBER}.get(spec.get('emphasis', {}).get(key), TEXT)
        draw_caption(im, txt, t - w['start'], col)
    if s['set'] == 'end':
        d2 = ImageDraw.Draw(im)
        f1, f2, f3 = cap_font(104), cap_font(56), cap_font(40)
        a = min(1.0, lt / 0.25)
        y = 1200
        word = 'PLAN'
        t1 = 'Comment '
        total = f1.getlength(t1 + word)
        x = (W - total) / 2
        d2.text((x, y), t1, font=f1, fill=TEXT, stroke_width=10, stroke_fill=(0, 0, 0))
        px = x + f1.getlength(t1)
        if a >= 1.0:
            d2.rectangle([px - 14, y - 6, px + f1.getlength(word) + 14, y + 120], fill=BLUE)
        d2.text((px, y), word, font=f1, fill=(6, 8, 18) if a >= 1.0 else TEXT)
        sub = 'cramrade.app'
        d2.text(((W - f2.getlength(sub)) / 2, 1360), sub, font=f2, fill=BLUE)
        note = spec.get('end_note', '')  # Minh 2026-10-30: no "Beta, for students 18+" line on the end card
        if note:
            d2.text(((W - f3.getlength(note)) / 2, 1440), note, font=f3, fill=(163, 171, 209))
    return im


def render(spec_path, out, sheet=None, bed=None):
    spec = json.load(open(spec_path))
    base = os.path.dirname(os.path.abspath(spec_path))
    words = json.load(open(os.path.join(base, spec['words'])))
    total = spec['end_t']
    nframes = int(total * FPS)
    silent = out + '.silent.mp4'
    proc = subprocess.Popen([R.FFMPEG, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                             '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast',
                             '-crf', '18', '-pix_fmt', 'yuv420p', silent], stdin=subprocess.PIPE)
    stills = []
    marks = [s['t'] + 0.6 for s in spec['shots']]
    for i in range(nframes):
        t = i / FPS
        im = frame(spec, words, t)
        proc.stdin.write(im.tobytes())
        if marks and t >= marks[0]:
            stills.append(im.resize((270, 480)))
            marks.pop(0)
    proc.stdin.close()
    proc.wait()
    wav = out + '.wav'
    build_audio(os.path.join(base, spec['voice']), spec['shots'], total, wav, bed_file=bed)
    subprocess.run([R.FFMPEG, '-y', '-loglevel', 'error', '-i', silent, '-i', wav, '-c:v', 'copy',
                    '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                    '-movflags', '+faststart', out], check=True)
    os.remove(silent)
    os.remove(wav)
    if sheet and stills:
        cols = 6
        rows = math.ceil(len(stills) / cols)
        sh = Image.new('RGB', (cols * 280, rows * 490), (40, 40, 40))
        for k, st in enumerate(stills):
            sh.paste(st, ((k % cols) * 280 + 5, (k // cols) * 490 + 5))
        sh.save(sheet)
    print(f'rendered {out} ({total:.1f}s)')


if __name__ == '__main__':
    a = sys.argv[1:]
    sheet = a[a.index('--sheet') + 1] if '--sheet' in a else None
    bed = a[a.index('--bed') + 1] if '--bed' in a else None
    render(a[0], a[1], sheet, bed)
