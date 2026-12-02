#!/usr/bin/env python3
"""
Builds the BCS NOC Plymouth boot theme.

usage: build_theme.py logo.png Orbitron.ttf OUTDIR

Writes OUTDIR/        1x artwork (1920x1080 screens)
       OUTDIR/x2/     2x artwork (4K screens) - loaded directly, never upscaled at boot
       trace_data.script, preview_static.png, grub_bg_4k.png   (next to OUTDIR)

The splash is the dashboard interlude on black (same layout and lane geometry as
interlude.js.in); logo/glow/text are also embedded in the interlude itself.

Everything is drawn once at 2x (3840x2160) and the 1x set is an exact 2:1
downscale, so both sets line up with the same design-space coordinates.
"""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

LOGO_SRC, FONT, OUT = sys.argv[1:4]
BASE = os.path.dirname(os.path.abspath(OUT))
os.makedirs(f"{OUT}/x2", exist_ok=True)

K = 2                    # render scale
W, H = 1920, 1080        # design space
CX = 960

BG_TOP = (7, 13, 28)
BG_BOT = (2, 5, 12)
TRACE = (52, 112, 235)
TRACE_GLOW = (30, 85, 230)
BLUE_HOT = (120, 175, 255)
RED_HOT = (235, 45, 70)

LOGO_H = 330
LOGO_CY = 445
TEXT_CY = 705
BAR_Y = 776
BAR_W = 380


def save_pair(img, name):
    """img is 2x; save it to x2/ and a half-size copy to the 1x set."""
    if img.width % 2 or img.height % 2:
        pad = Image.new("RGBA", (img.width + img.width % 2, img.height + img.height % 2), (0, 0, 0, 0))
        pad.paste(img, (0, 0))
        img = pad
    img.save(f"{OUT}/x2/{name}", optimize=True)
    img.resize((img.width // 2, img.height // 2), Image.LANCZOS).save(f"{OUT}/{name}", optimize=True)
    return img


# ================================================================ logo + glow
src = Image.open(LOGO_SRC).convert("RGBA")
src = src.crop(src.getbbox())
lw = round(src.width * LOGO_H / src.height)               # design width
logo = src.resize((lw * K, LOGO_H * K), Image.LANCZOS)
save_pair(logo, "logo.png")
LOGO_X0 = CX - lw // 2
LOGO_Y0 = LOGO_CY - LOGO_H // 2
LOGO_X1 = LOGO_X0 + lw
LOGO_Y1 = LOGO_Y0 + LOGO_H

GPAD = 140
a = logo.getchannel("A")
g = Image.new("L", ((lw + 2 * GPAD) * K, (LOGO_H + 2 * GPAD) * K), 0)
g.paste(a, (GPAD * K, GPAD * K))
g = g.filter(ImageFilter.GaussianBlur(38 * K)).point(lambda v: min(255, int(v * 1.25)))
solid = np.asarray(a) > 20
lab, _ = ndimage.label(~solid)
border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
holes = np.isin(lab, [l for l in np.unique(lab) if l not in border and l != 0])
holes = ndimage.binary_dilation(holes, iterations=2 * K)
garr = np.asarray(g).copy()
garr[GPAD * K:GPAD * K + LOGO_H * K, GPAD * K:GPAD * K + lw * K][holes] = 0
glow = Image.new("RGBA", g.size, (40, 100, 255, 0))
glow.putalpha(Image.fromarray(garr))
save_pair(glow, "logo_glow.png")

# ================================================================ text
font = ImageFont.truetype(FONT, 92 * K)
font.set_variation_by_name("Black")
TEXT, SPACING = "BCS NOC", 20 * K
adv = [font.getlength(ch) for ch in TEXT]
asc, desc = font.getmetrics()
TP = 30 * K
t = Image.new("RGBA", (int(sum(adv) + SPACING * (len(TEXT) - 1)) + 2 * TP, asc + desc + 2 * TP), (0, 0, 0, 0))
dt = ImageDraw.Draw(t)
x = TP
for ch, ad in zip(TEXT, adv):
    dt.text((x, TP), ch, font=font, fill=(240, 245, 255, 255))
    x += ad + SPACING
t = t.crop(t.getbbox())
tw = t.width + 2 * TP; th = t.height + 2 * TP
tw += tw % 2; th += th % 2
tf = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
tf.paste(t, (TP, TP))
halo = Image.new("RGBA", tf.size, (60, 120, 255, 0))
halo.putalpha(tf.getchannel("A").filter(ImageFilter.GaussianBlur(12 * K)).point(lambda v: int(v * 0.55)))
text_img = save_pair(Image.alpha_composite(halo, tf), "text.png")
TEXT_W, TEXT_H = text_img.width // K, text_img.height // K

# "BCS" over "TECHNOLOGY DEPARTMENT" for the blanket; the first line matches BCS NOC exactly
def spaced(txt, fnt, sp):
    adv_ = [fnt.getlength(c_) for c_ in txt]
    w_ = int(sum(adv_) + sp * (len(txt) - 1))
    im_ = Image.new("RGBA", (w_ + 4 * K, fnt.getmetrics()[0] + fnt.getmetrics()[1] + 4 * K), (0, 0, 0, 0))
    d_ = ImageDraw.Draw(im_)
    x_ = 2 * K
    for c_, a_ in zip(txt, adv_):
        d_.text((x_, 2 * K), c_, font=fnt, fill=(240, 245, 255, 255)); x_ += a_ + sp
    return im_.crop(im_.getbbox())
sub_font = ImageFont.truetype(FONT, 38 * K)
sub_font.set_variation_by_name("Bold")
l1 = spaced("BCS", font, SPACING)
l2 = spaced("TECHNOLOGY DEPARTMENT", sub_font, 9 * K)
GAP2 = 26 * K
w2 = max(l1.width, l2.width) + 2 * TP; h2 = l1.height + GAP2 + l2.height + 2 * TP
w2 += w2 % 2; h2 += h2 % 2
t2 = Image.new("RGBA", (w2, h2), (0, 0, 0, 0))
t2.paste(l1, ((w2 - l1.width) // 2, TP))
t2.paste(l2, ((w2 - l2.width) // 2, TP + l1.height + GAP2))
halo2 = Image.new("RGBA", t2.size, (60, 120, 255, 0))
halo2.putalpha(t2.getchannel("A").filter(ImageFilter.GaussianBlur(12 * K)).point(lambda v: int(v * 0.55)))
text2_img = save_pair(Image.alpha_composite(halo2, t2), "text_dept.png")
TEXT2_W, TEXT2_H = text2_img.width // K, text2_img.height // K

# "HAPPY HOLIDAYS" for the holiday blanket (warm gold, same lettering style)
def spaced_col(txt, fnt, sp, col):
    im_ = spaced(txt, fnt, sp)
    a_ = im_.getchannel("A")
    im_ = Image.new("RGBA", im_.size, col + (0,)); im_.putalpha(a_)
    return im_
gfont = ImageFont.truetype(FONT, 34 * K)
gfont.set_variation_by_name("Bold")
gl = spaced_col("HAPPY HOLIDAYS", gfont, 12 * K, (255, 214, 130))
gw = gl.width + 2 * TP; gh = gl.height + 2 * TP
gw += gw % 2; gh += gh % 2
g3 = Image.new("RGBA", (gw, gh), (0, 0, 0, 0)); g3.paste(gl, (TP, TP))
gh3 = Image.new("RGBA", g3.size, (255, 170, 60, 0))
gh3.putalpha(g3.getchannel("A").filter(ImageFilter.GaussianBlur(10 * K)).point(lambda v: int(v * 0.6)))
save_pair(Image.alpha_composite(gh3, g3), "text_greet.png")
# ================================================================ boot splash: the NOC interlude, on black
# Same layout and lane geometry as the dashboard interlude (interlude.js.in) on a 1920x1080 screen:
# the B with its glow and halo, network lanes running in from three sides, data pulses running in
# along them and sparking at the break, red inner pins, BCS NOC, and the sweeping bar.
VW, VH = W, H
D = min(VW, VH)
BL = (95, 175, 255)
AC = (232, 44, 68)
LH_ = round(min(VH * 0.28, VW * 0.2 * 330 / 415))
LW_ = round(LH_ * 415 / 330)
SC = LH_ / 330
cx, cy = VW / 2, round(VH * 0.36)
C_hw, C_hh = LW_ / 2 + LH_ * 0.04, LH_ / 2 + LH_ * 0.04
GAP_IN, GAP_OUT = LH_ * 0.16, LH_ * 0.3
text_top = round(cy + LH_ / 2 + VH * 0.055)
TW_, TH_ = 656 * SC, 127 * SC
bar_y = text_top + TH_ + VH * 0.03
bar_w = round(min(VW * 0.6, 420 * SC * 1.6))
panel = dict(x0=cx - TW_ / 2 - 40, x1=cx + TW_ / 2 + 40, y0=text_top - 20, y1=bar_y + 30)


def scaled(im2x, f):
    return im2x.resize((max(2, round(im2x.width * f)), max(2, round(im2x.height * f))), Image.LANCZOS)


# boot-size artwork (the interlude draws the splash artwork at SC)
b_logo = save_pair(logo.resize((LW_ * K, LH_ * K), Image.LANCZOS), "b_logo.png")
gp_ = round(GPAD * SC)
b_glow = save_pair(glow.resize(((LW_ + 2 * gp_) * K, (LH_ + 2 * gp_) * K), Image.LANCZOS), "b_glow.png")
b_text = save_pair(scaled(text_img, SC), "b_text.png")
B = dict(LOGO_X=round(cx - LW_ / 2), LOGO_Y=round(cy - LH_ / 2), GLOW_X=round(cx - LW_ / 2) - gp_, GLOW_Y=round(cy - LH_ / 2) - gp_,
         TEXT_X=round(cx - b_text.width / K / 2), TEXT_Y=text_top, BAR_X=round(cx - bar_w / 2), BAR_Y=round(bar_y), BAR_W=bar_w,
         CX=round(cx), CY=cy)


def radial(size, stops, name, k=K):
    n = int(round(size * k))
    yy, xx = np.mgrid[0:n, 0:n]
    r = np.hypot(xx - (n - 1) / 2, yy - (n - 1) / 2) / (n / 2)
    out = np.zeros((n, n, 4), np.float32)
    for c in range(4):
        out[..., c] = np.interp(r, [s_[0] for s_ in stops], [s_[1][c] for s_ in stops])
    return save_pair(Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA"), name)


def sprite_stops(col):                  # the interlude's pulse sprite (white core, coloured falloff)
    return [(0, (255, 255, 255, 255)), (0.18, (*col, 230)), (0.5, (*col, 56)), (1.0, (*col, 0))]


radial(22, sprite_stops(BL), "p_reveal.png")       # reveal head
radial(18, sprite_stops(BL), "p_head.png")         # data pulse head
radial(6, sprite_stops(BL), "p_dot_b.png")         # spark particles
radial(6, sprite_stops(AC), "p_dot_r.png")
SPARK_SIZES = [34, 30, 26, 22, 19, 16, 13, 11]
for i_, z_ in enumerate(SPARK_SIZES):
    radial(z_, sprite_stops(AC), f"p_spark{i_}.png")

# halo behind the logo: accent at the centre, blue further out (full strength; the script fades it)
HR = LH_ * 1.5
n_ = int(2 * HR * K)
yy, xx = np.mgrid[0:n_, 0:n_]
r_ = np.hypot(xx - n_ / 2, yy - n_ / 2) / (n_ / 2)
a1 = np.interp(r_, [0, 0.5, 1], [0.13, 0.0, 0.0]); a2 = np.interp(r_, [0, 0.5, 1], [0.0, 0.08, 0.0])
ha = np.zeros((n_, n_, 4), np.float32)
for c in range(3):
    ha[..., c] = (AC[c] * a1 + 40 * (c == 0) * a2 + 100 * (c == 1) * a2 + 255 * (c == 2) * a2) / np.maximum(a1 + a2, 1e-6)
ha[..., 3] = np.minimum(1, a1 + a2) * 255 + np.random.default_rng(5).uniform(0, 1, a1.shape) * (a1 + a2 > 0.002)   # dithered: no rings
halo_img = Image.fromarray(ha.clip(0, 255).astype(np.uint8), "RGBA")
# a soft gradient: one 1x copy is enough for any screen (the script scales it), and the dither
# keeps it from banding once scaled
halo_img.resize((halo_img.width // 2, halo_img.height // 2), Image.LANCZOS).save(f"{OUT}/b_halo.png", optimize=True)
B["HALO_X"], B["HALO_Y"] = round(cx - HR), round(cy - HR)

# tail segments, one per direction the lanes run in (they only turn by 45 degrees)
TSEG = 24
for o_ in range(4):
    n2 = 40 * K * 2
    im = Image.new("L", (n2, n2), 0)
    d_ = ImageDraw.Draw(im)
    ang = o_ * math.pi / 4
    hx, hy = math.cos(ang) * (TSEG / 2 + 1) * K * 2, math.sin(ang) * (TSEG / 2 + 1) * K * 2
    d_.line([(n2 / 2 - hx, n2 / 2 - hy), (n2 / 2 + hx, n2 / 2 + hy)], fill=255, width=int(2 * K * 2))
    im = im.resize((n2 // 2, n2 // 2), Image.LANCZOS)
    core = np.asarray(im, np.float32) / 255
    halo_ = np.asarray(im.filter(ImageFilter.GaussianBlur(2.5 * K)), np.float32) / 255
    a_ = np.clip(core * 0.75 + halo_ * 0.35, 0, 1)
    arr = np.zeros(a_.shape + (4,), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = BL
    arr[..., 3] = (a_ * 255).astype(np.uint8)
    save_pair(Image.fromarray(arr, "RGBA"), f"p_tail{o_}.png")

# ---------------------------------------------------------------- lane geometry (interlude.js route/offset/lane)
rng = random.Random(int(os.environ.get("BCS_SPLASH_SEED", "11")))
rnd = lambda a, b: a + rng.random() * (b - a)


def nrm(a, q):
    dx, dy = q[0] - a[0], q[1] - a[1]
    l_ = math.hypot(dx, dy) or 1
    return (-dy / l_, dx / l_)


def offset(p, o):
    out = []
    for i in range(len(p)):
        a, q, r = p[max(0, i - 1)], p[i], p[min(len(p) - 1, i + 1)]
        n1 = nrm(a, q) if i else nrm(q, r)
        n2 = nrm(q, r) if i < len(p) - 1 else n1
        nx, ny = n1[0] + n2[0], n1[1] + n2[1]
        l_ = math.hypot(nx, ny) or 1
        nx /= l_; ny /= l_
        ch = (nx * n1[0] + ny * n1[1]) or 1
        out.append((q[0] + nx * o / ch, q[1] + ny * o / ch))
    return out


def in_panel(x, y):
    return panel["x0"] < x < panel["x1"] and panel["y0"] - 30 < y < panel["y1"] + 30


def route(x, y, base, first):
    pts = [(x, y)]
    d = base
    step = math.pi / 4
    x += math.cos(d) * first; y += math.sin(d) * first; pts.append((x, y))
    for _ in range(40):
        ln = D * rnd(0.05, 0.15)
        d = base if d != base else [base - step, base, base + step][int(rng.random() * 3)]
        nx, ny = x + math.cos(d) * ln, y + math.sin(d) * ln
        if in_panel(nx, ny):
            d = base; nx, ny = x + math.cos(d) * ln, y + math.sin(d) * ln
        x, y = nx, ny; pts.append((x, y))
        if x < -30 or x > VW + 30 or y < -30 or y > VH + 30:
            break
    return pts


lanes = []
pitch = LH_ * 0.15
for ang, n, pin in ((-math.pi / 2, 5, lambda k: (cx + k, cy - C_hh)),
                    (math.pi, 4, lambda k: (cx - C_hw, cy + k)),
                    (0.0, 4, lambda k: (cx + C_hw, cy + k))):
    p0 = pin(0)
    centre = route(p0[0], p0[1], ang, GAP_OUT + D * rnd(0.02, 0.06))
    for k in range(n):
        o = (k - (n - 1) / 2) * pitch
        sgn = 1 if ang in (0.0, -math.pi / 2) else -1
        off = offset(centre, o * sgn)
        off[0] = pin(o)
        pts = list(reversed(off))                       # edge -> logo
        Ls = [0.0]
        for i in range(1, len(pts)):
            Ls.append(Ls[-1] + math.dist(pts[i - 1], pts[i]))
        npul = 1 + (1 if rng.random() < 0.35 else 0)
        lanes.append(dict(p=[(round(x, 1), round(y, 1)) for x, y in pts], L=Ls, len=Ls[-1],
                          g1=Ls[-1] - GAP_OUT, g0=Ls[-1] - GAP_IN, np=npul))


def at(ln, s):
    p, Ls = ln["p"], ln["L"]
    if s <= 0:
        return p[0]
    for i in range(1, len(Ls)):
        if Ls[i] >= s:
            f_ = (s - Ls[i - 1]) / (Ls[i] - Ls[i - 1])
            return (p[i - 1][0] + (p[i][0] - p[i - 1][0]) * f_, p[i - 1][1] + (p[i][1] - p[i - 1][1]) * f_)
    return p[-1]


def cut(ln, s0, s1):
    out = [at(ln, s0)]
    for i in range(1, len(ln["L"])):
        if s0 < ln["L"][i] < s1:
            out.append(ln["p"][i])
    out.append(at(ln, s1))
    return out


# how much of the interlude's vignette and lettering shade is left at a point (baked into the static art)
def keep(x, y):
    r = np.hypot((x - VW / 2) / (0.8 * VW / 2), (y - VH / 2) / (0.75 * VH / 2))
    v = 1 - 0.88 * np.clip((r - 0.45) / 0.55, 0, 1)
    shy = text_top + (bar_y - text_top) / 2
    rs = np.hypot((x - cx) / (min(VW * 0.9, TW_ * 1.25) / 2), (y - shy) / (VH * 0.13))
    sh = np.interp(rs, [0, 0.6, 1], [0.85, 0.55, 0.0])
    return v * (1 - sh)


# ---------------------------------------------------------------- lane art: blue network (chunked for the reveal) + red pins
SS = 2
PAD = 10
CHUNK = 36
LANE_A = 0.34 * 0.92


def stroke(paths, col, alpha, width, circles=(), bbox=None):
    """antialiased strokes -> (RGBA uint8 array at 2x, x0, y0 in design px)"""
    xs = [p[0] for pp in paths for p in pp] + [c_[0] for c_ in circles]
    ys = [p[1] for pp in paths for p in pp] + [c_[1] for c_ in circles]
    x0 = int(math.floor(min(xs))) - PAD; y0 = int(math.floor(min(ys))) - PAD
    x1 = int(math.ceil(max(xs))) + PAD; y1 = int(math.ceil(max(ys))) + PAD
    x0 -= x0 % 1; cw_, ch_ = (x1 - x0) * K, (y1 - y0) * K
    u = K * SS
    im = Image.new("L", (cw_ * SS, ch_ * SS), 0)
    d_ = ImageDraw.Draw(im)
    for pp in paths:
        d_.line([((x - x0) * u, (y - y0) * u) for x, y in pp], fill=255, width=max(1, round(width * u)), joint="curve")
    for (ex, ey) in circles:
        rr_ = 2.2 * u
        d_.ellipse([(ex - x0) * u - rr_ - width * u / 2, (ey - y0) * u - rr_ - width * u / 2,
                    (ex - x0) * u + rr_ + width * u / 2, (ey - y0) * u + rr_ + width * u / 2], fill=255)
        d_.ellipse([(ex - x0) * u - rr_ + width * u / 2, (ey - y0) * u - rr_ + width * u / 2,
                    (ex - x0) * u + rr_ - width * u / 2, (ey - y0) * u + rr_ - width * u / 2], fill=0)
    im = im.resize((cw_, ch_), Image.LANCZOS)
    a_ = np.asarray(im, np.float32) / 255 * alpha
    gy, gx = np.mgrid[0:ch_, 0:cw_]
    a_ = a_ * keep(x0 + (gx + 0.5) / K, y0 + (gy + 0.5) / K)
    arr = np.zeros((ch_, cw_, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = col
    arr[..., 3] = (a_ * 255).clip(0, 255).astype(np.uint8)
    return arr, x0, y0


def nearest_param(px, py, pts):
    best_d = np.full(px.shape, np.inf); best_s = np.zeros(px.shape); acc = 0.0
    for i in range(len(pts) - 1):
        ax, ay = pts[i]; bx, by = pts[i + 1]
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy or 1e-9; L_ = math.sqrt(L2)
        tt = np.clip(((px - ax) * vx + (py - ay) * vy) / L2, 0, 1)
        dd = (px - (ax + tt * vx)) ** 2 + (py - (ay + tt * vy)) ** 2
        m = dd < best_d
        best_d[m] = dd[m]; best_s[m] = acc + tt[m] * L_
        acc += L_
    return best_s


def save_piece(arr, x0, y0, name):
    pim = Image.fromarray(arr, "RGBA")
    bb = pim.getbbox()
    if not bb:
        return None
    bx0, by0, bx1, by1 = bb
    bx0 -= bx0 % 2; by0 -= by0 % 2; bx1 += bx1 % 2; by1 += by1 % 2
    save_pair(pim.crop((bx0, by0, bx1, by1)), name)
    return (name, x0 + bx0 // K, y0 + by0 // K)


static = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
cid = 0
for li, ln in enumerate(lanes):
    blue = cut(ln, 0, ln["g1"])
    arr, x0, y0 = stroke([blue], BL, LANE_A, 1.8)
    static.alpha_composite(Image.fromarray(arr, "RGBA"), (x0 * K, y0 * K))
    gy, gx = np.mgrid[0:arr.shape[0], 0:arr.shape[1]]
    s = nearest_param(x0 + (gx + 0.5) / K, y0 + (gy + 0.5) / K, blue)
    nch = max(1, math.ceil(ln["g1"] / CHUNK))
    edges = np.linspace(0, ln["g1"], nch + 1)
    ln["chunks"] = []
    for ci in range(nch):
        lo, hi = edges[ci], edges[ci + 1]
        m = (s >= lo) & ((s < hi) if ci < nch - 1 else (s <= hi + 2))
        part = arr.copy(); part[~m, 3] = 0
        r_ = save_piece(part, x0, y0, f"c{cid:03d}.png")
        if r_:
            ln["chunks"].append(r_ + (lo, hi)); cid += 1
    # red inner pin, from the inner break to the logo
    pin = cut(ln, ln["g0"], ln["len"])
    arr, x0, y0 = stroke([pin], AC, 1.0, 1.8, circles=[at(ln, ln["g0"])])
    ln["pin"] = save_piece(arr, x0, y0, f"pin{li:02d}.png")
    preview_pin = arr.astype(np.float32); preview_pin[..., 3] *= 0.7
    static.alpha_composite(Image.fromarray(preview_pin.astype(np.uint8), "RGBA"), (x0 * K, y0 * K))

# the rings at the outer break (appear when the network has drawn)
rings = [at(ln, ln["g1"]) for ln in lanes]
arr, x0, y0 = stroke([], BL, LANE_A, 1.8, circles=rings)
RINGS = save_piece(arr, x0, y0, "rings.png")
static.alpha_composite(Image.fromarray(arr, "RGBA"), (x0 * K, y0 * K))

# ---------------------------------------------------------------- the shine that sweeps across the B (every 6 s)
NSW = 24
la_ = np.asarray(b_logo.getchannel("A"), np.float32) / 255
lwk, lhk = b_logo.width, b_logo.height
yy, xx = np.mgrid[0:lhk, 0:lwk]
sweeps = []
for fi in range(NSW):
    f_ = (fi + 0.5) / NSW
    bw = lwk * 0.35
    x_ = -bw * 1.6 + (lwk + bw * 3.2) * f_
    u_ = (xx - 0.36 * yy - x_) / bw                       # skewX(-20deg)
    band = np.where((u_ >= 0) & (u_ <= 1), 0.6 * (1 - np.abs(u_ - 0.5) * 2), 0)
    a_ = band * la_
    arr = np.zeros((lhk, lwk, 4), np.uint8); arr[..., :3] = 255; arr[..., 3] = (a_ * 255).astype(np.uint8)
    r_ = save_piece(arr, B["LOGO_X"], B["LOGO_Y"], f"sw{fi:02d}.png")
    sweeps.append(r_)

# ---------------------------------------------------------------- the bar's sweep (pre-clipped to the bar)
NBS = 48
bwk, bhk = bar_w * K, 3 * K
bars = []
for fi in range(NBS):
    f_ = fi / (NBS - 1)
    sx = (-0.4 + 1.4 * f_) * bwk; sw = bwk * 0.4
    xs_ = np.arange(bwk)
    u_ = (xs_ - sx) / sw
    a_ = np.where((u_ >= 0) & (u_ <= 1), 1 - np.abs(u_ - 0.5) * 2, 0)
    arr = np.zeros((bhk, bwk, 4), np.uint8); arr[..., 0], arr[..., 1], arr[..., 2] = AC
    arr[..., 3] = (np.tile(a_, (bhk, 1)) * 255).astype(np.uint8)
    bars.append(save_piece(arr, B["BAR_X"], B["BAR_Y"], f"bar{fi:02d}.png"))
save_pair(Image.new("RGBA", (bwk, bhk), (120, 170, 240, 51)), "bar_track.png")

# ---------------------------------------------------------------- "RESTARTING" etc. under the bar
mfont = ImageFont.truetype(FONT, 20 * K)
mfont.set_variation_by_name("Bold")
for key_, txt_ in (("reboot", "RESTARTING"), ("shutdown", "SHUTTING DOWN"), ("updates", "INSTALLING UPDATES")):
    im = spaced(txt_, mfont, 7 * K)
    a_ = im.getchannel("A").point(lambda v: int(v * 0.8))
    im = Image.new("RGBA", im.size, (150, 185, 235, 0)); im.putalpha(a_)
    im2 = Image.new("RGBA", (im.width + im.width % 2, im.height + im.height % 2), (0, 0, 0, 0)); im2.paste(im, (0, 0))
    save_pair(im2, f"mode_{key_}.png")
B["MODE_Y"] = round(bar_y + 34)

# ---------------------------------------------------------------- previews (1x)
half = lambda im: im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
prev = Image.new("RGBA", (W, H), (0, 0, 0, 255))
hal = half(halo_img)
prev.alpha_composite(hal, (B["HALO_X"], B["HALO_Y"]))
prev.alpha_composite(half(static))
prev.alpha_composite(half(b_glow), (B["GLOW_X"], B["GLOW_Y"]))
prev.alpha_composite(half(b_logo), (B["LOGO_X"], B["LOGO_Y"]))
prev.alpha_composite(half(b_text), (B["TEXT_X"], B["TEXT_Y"]))
prev.alpha_composite(Image.new("RGBA", (bar_w, 3), (120, 170, 240, 51)), (B["BAR_X"], B["BAR_Y"]))
prev.convert("RGB").save(os.path.join(BASE, "preview_static.png"))
# the GRUB theme's background is this same picture, without the bar
grub_bg = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 255))
grub_bg.alpha_composite(halo_img, (B["HALO_X"] * K, B["HALO_Y"] * K))
grub_bg.alpha_composite(static)
grub_bg.alpha_composite(b_glow, (B["GLOW_X"] * K, B["GLOW_Y"] * K))
grub_bg.alpha_composite(b_logo, (B["LOGO_X"] * K, B["LOGO_Y"] * K))
grub_bg.alpha_composite(b_text, (B["TEXT_X"] * K, B["TEXT_Y"] * K))
ga_ = np.asarray(grub_bg, np.float32)
ga_[..., :3] += np.random.default_rng(6).uniform(0, 1, ga_.shape[:2] + (1,))     # dither the gradients
Image.fromarray(ga_.clip(0, 255).astype(np.uint8), "RGBA").save(os.path.join(BASE, "grub_bg_4k.png"))

# ---------------------------------------------------------------- script data
def f1(v):
    return f"{v:.1f}"


def orient(a, b):
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    return int(round(ang / (math.pi / 4))) % 4


lines = [f"global.NL = {len(lanes)};"]
for i, ln in enumerate(lanes):
    p = f"global.ln[{i}]"
    lines.append(f"{p}.n = {len(ln['p'])}; {p}.len = {f1(ln['len'])}; {p}.g1 = {f1(ln['g1'])}; {p}.g0 = {f1(ln['g0'])}; "
                 f"{p}.np = {ln['np']}; {p}.nc = {len(ln['chunks'])};")
    for j, (x, y) in enumerate(ln["p"]):
        o_ = orient(ln["p"][j], ln["p"][j + 1]) if j + 1 < len(ln["p"]) else 0
        v_ = float(keep(np.array(x), np.array(y)))
        lines.append(f"{p}.px[{j}] = {f1(x)}; {p}.py[{j}] = {f1(y)}; {p}.ps[{j}] = {f1(ln['L'][j])}; {p}.po[{j}] = {o_}; {p}.pv[{j}] = {v_:.2f};")
    for j, (fn, x_, y_, lo, hi) in enumerate(ln["chunks"]):
        lines.append(f'{p}.cf[{j}] = "{fn}"; {p}.cx[{j}] = {x_}; {p}.cy[{j}] = {y_}; {p}.ca[{j}] = {f1(lo)}; {p}.cb[{j}] = {f1(hi)};')
    fn, x_, y_ = ln["pin"]
    lines.append(f'{p}.pf = "{fn}"; {p}.pinx = {x_}; {p}.piny = {y_};')
lines.append(f'global.RINGS_X = {RINGS[1]}; global.RINGS_Y = {RINGS[2]};')
lines.append(f"global.NSW = {NSW};")
for i, r_ in enumerate(sweeps):
    fn, x_, y_ = r_ or ("", 0, 0)
    lines.append(f'global.swf[{i}] = "{fn}"; global.swx[{i}] = {x_}; global.swy[{i}] = {y_};')
lines.append(f"global.NBS = {NBS};")
for i, r_ in enumerate(bars):
    if r_:
        lines.append(f'global.bsf[{i}] = "{r_[0]}"; global.bsx[{i}] = {r_[1]};')
    else:
        lines.append(f'global.bsf[{i}] = ""; global.bsx[{i}] = 0;')
lines.append(f"global.NSPARK_IMG = {len(SPARK_SIZES)};")
for k_, v_ in B.items():
    lines.append(f"global.{k_} = {v_};")
lines.append(f"global.D = {D}; global.TSEG = {TSEG};")
with open(os.path.join(BASE, "trace_data.script"), "w") as fh:
    fh.write("\n".join(lines) + "\n")
print("lanes:", len(lanes), "chunks:", cid, "files:", len(os.listdir(OUT)))
