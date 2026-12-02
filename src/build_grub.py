#!/usr/bin/env python3
"""
Builds the BCS NOC GRUB theme: the boot splash's first frame (black, the B with its glow,
the network lanes, BCS NOC) with the boot menu and the countdown bar under the lettering.

usage: build_grub.py grub_bg_4k.png OUTDIR      (run after build_theme.py; needs grub-mkfont)
"""
import os, shutil, subprocess, sys
from PIL import Image

BG, OUT = sys.argv[1:3]
os.makedirs(OUT, exist_ok=True)

# GRUB is asked for 1920x1080; on any other mode the picture is scaled to fit, padded with black
bg = Image.open(BG).convert("RGB").resize((1920, 1080), Image.LANCZOS)
# the countdown's track sits in the picture (GRUB draws only the elapsed part, in red, over it)
bg.paste((27, 43, 68), (634, 991, 1287, 994))
bg.save(f"{OUT}/background.png", optimize=True)


def px(name, w, h, rgba):
    Image.new("RGBA", (w, h), rgba).save(f"{OUT}/{name}")


# the highlighted entry: faint blue fill, a thin blue frame, a red pin on the left (like the interlude's)
FILL = (40, 100, 255, 46)
EDGE = (95, 175, 255, 110)
px("select_c.png", 8, 8, FILL)
px("select_n.png", 8, 1, EDGE)
px("select_s.png", 8, 1, EDGE)
px("select_e.png", 1, 8, EDGE)
px("select_ne.png", 1, 1, EDGE)
px("select_se.png", 1, 1, EDGE)
w = Image.new("RGBA", (4, 8), FILL)
for y in range(8):
    for x in range(3):
        w.putpixel((x, y), (232, 44, 68, 255))
w.save(f"{OUT}/select_w.png")
px("select_nw.png", 4, 1, (232, 44, 68, 255))
px("select_sw.png", 4, 1, (232, 44, 68, 255))
# the box around the GRUB command line / editor, if anyone opens it
for n, (ww, hh) in {"c": (8, 8), "n": (8, 2), "s": (8, 2), "e": (2, 8), "w": (2, 8),
                    "ne": (2, 2), "nw": (2, 2), "se": (2, 2), "sw": (2, 2)}.items():
    px(f"term_{n}.png", ww, hh, (4, 8, 18, 240) if n == "c" else (60, 110, 200, 160))

# the countdown: GRUB won't draw a progress bar thinner than about 24 px, so the bar is 24 px of
# transparent border around a 3 px line (track blue, elapsed time in BCS red, like the interlude's bar)
for pre, col in (("bar", (0, 0, 0, 0)), ("hl", (232, 44, 68, 255))):
    px(f"{pre}_c.png", 4, 3, col)
    for side in ("n", "s"):
        px(f"{pre}_{side}.png", 4, 10, (0, 0, 0, 0))
    for side in ("ne", "nw", "se", "sw"):
        px(f"{pre}_{side}.png", 1, 10, (0, 0, 0, 0))
    px(f"{pre}_e.png", 1, 3, col)
    px(f"{pre}_w.png", 1, 3, col)

fonts = {"bcs-item.pf2": ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22),
         "bcs-small.pf2": ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15),
         "bcs-mono.pf2": ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 18),
         "bcs-tiny.pf2": ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 2)}     # sizes the countdown bar
RANGES = "0x20-0x7E,0xA0-0x17F,0x2000-0x206F,0x2190-0x21FF,0x2500-0x259F"   # Latin, punctuation, arrows, box drawing
mk = shutil.which("grub-mkfont")
if not mk:
    sys.exit("build_grub.py: grub-mkfont is missing (apt install grub-common)")
for name, (ttf, size) in fonts.items():
    subprocess.run([mk, "-r", RANGES, "-s", str(size), "-o", f"{OUT}/{name}", ttf], check=True)

# names GRUB knows the fonts by: "<family> <style> <size>"
ITEM, SMALL, MONO, TINY = "DejaVu Sans Bold 22", "DejaVu Sans Regular 15", "DejaVu Sans Mono Regular 18", "DejaVu Sans Regular 2"
open(f"{OUT}/theme.txt", "w").write(f"""# BCS NOC GRUB theme (built by src/build_grub.py)
title-text: ""
desktop-image: "background.png"
desktop-image-scale-method: "padding"
desktop-image-h-align: "center"
desktop-image-v-align: "center"
desktop-color: "#000000"
terminal-font: "{MONO}"
terminal-box: "term_*.png"
terminal-left: "10%"
terminal-top: "10%"
terminal-width: "80%"
terminal-height: "80%"

+ boot_menu {{
    left = 33%
    top = 69%
    width = 34%
    height = 21%
    item_font = "{ITEM}"
    selected_item_font = "{ITEM}"
    item_color = "#7f97bd"
    selected_item_color = "#ffffff"
    item_height = 38
    item_padding = 16
    item_spacing = 4
    icon_width = 0
    icon_height = 0
    item_icon_space = 0
    selected_item_pixmap_style = "select_*.png"
    scrollbar = false
}}

+ progress_bar {{
    id = "__timeout__"
    left = 33%
    top = 90%
    width = 34%
    height = 23
    font = "{TINY}"
    text = ""
    show_text = false
    bar_style = "bar_*.png"
    highlight_style = "hl_*.png"
}}

+ label {{
    left = 0
    top = 94%
    width = 100%
    height = 20
    align = "center"
    color = "#4d6488"
    font = "{SMALL}"
    text = "arrow keys to choose  -  enter to start  -  e to edit"
}}
""")
print("grub theme:", sorted(os.listdir(OUT)))
