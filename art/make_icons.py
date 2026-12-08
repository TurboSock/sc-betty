"""Draws SC Betty icon concepts (original art, no game assets). Run with any Python that has Pillow."""
import math, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 1024                      # draw big, shrink for smooth edges
OUT = os.path.dirname(os.path.abspath(__file__))

def font(size, bold=True):
    for name in (("seguisb.ttf", "segoeuib.ttf", "arialbd.ttf") if bold else ("segoeui.ttf", "arial.ttf")):
        try: return ImageFont.truetype(name, size)
        except OSError: pass
    return ImageFont.load_default()

def base():
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 40, S - 40, S - 40), 190, fill=(24, 28, 36, 255), outline=(70, 78, 92, 255), width=18)
    return im, d

def waves(d, cx, cy, r0, n, color, width, span=38, side=1):
    for i in range(n):
        r = r0 + i * 70
        a0, a1 = (-span, span) if side == 1 else (180 - span, 180 + span)
        d.arc((cx - r, cy - r, cx + r, cy + r), a0, a1, fill=color, width=width)

def glow(im, layer, radius=28):
    g = layer.filter(ImageFilter.GaussianBlur(radius))
    im.alpha_composite(g); im.alpha_composite(layer)

def concept_a():
    """Master-caution light: glowing amber annunciator button reading BETTY, sound waves."""
    im, d = base()
    lay = Image.new("RGBA", (S, S)); ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle((170, 300, 700, 720), 60, fill=(255, 170, 20, 255))
    ld.rounded_rectangle((200, 330, 670, 690), 45, fill=(255, 196, 60, 255))
    glow(im, lay, 40)
    d = ImageDraw.Draw(im)
    f = font(150)
    w = d.textlength("BETTY", font=f)
    d.text((435 - w / 2, 420), "BETTY", font=f, fill=(60, 30, 0, 255))
    waves(d, 700, 510, 120, 3, (255, 190, 50, 255), 34, 40)
    return im

def concept_b():
    """Pilot helmet with amber visor and a boom mic, sound waves."""
    im, d = base()
    cx, cy = 470, 520
    d.ellipse((cx - 300, cy - 330, cx + 300, cy + 300), fill=(210, 216, 226, 255))           # shell
    d.rectangle((cx - 300, cy + 60, cx + 300, cy + 300), fill=(24, 28, 36, 255))              # cut bottom
    d.rounded_rectangle((cx - 300, cy + 20, cx + 300, cy + 120), 40, fill=(160, 168, 182, 255))
    lay = Image.new("RGBA", (S, S)); ld = ImageDraw.Draw(lay)
    ld.chord((cx - 250, cy - 230, cx + 250, cy + 210), 180, 360, fill=(255, 160, 20, 255))  # visor
    ld.rectangle((cx - 250, cy - 12, cx + 250, cy + 20), fill=(255, 160, 20, 255))
    glow(im, lay, 22)
    d = ImageDraw.Draw(im)
    d.chord((cx - 190, cy - 190, cx + 120, cy + 60), 200, 260, fill=(255, 230, 160, 255))    # shine
    d.line((cx + 230, cy + 90, cx + 120, cy + 230, cx - 60, cy + 250), fill=(80, 86, 98, 255), width=30, joint="curve")
    d.ellipse((cx - 110, cy + 210, cx - 30, cy + 290), fill=(255, 170, 30, 255))             # mic
    waves(d, 800, 470, 60, 3, (255, 190, 50, 255), 30, 40)
    return im

def concept_c(text=True):
    """Windsock (a TurboSock nod) in warning stripes, blowing into sound waves."""
    im, d = base()
    d.line((210, 860, 210, 200), fill=(170, 178, 192, 255), width=34)                          # pole
    d.ellipse((185, 175, 235, 225), fill=(170, 178, 192, 255))
    # sock: 5 tapering bands, alternating orange / white, bending slightly
    x0, top, bot = 225, 230, 470
    bands = 5
    for i in range(bands):
        xa = x0 + i * 100; xb = xa + 100
        sa = (bot - top) * (1 - i * 0.12) / 2; sb = (bot - top) * (1 - (i + 1) * 0.12) / 2
        ya = (top + bot) / 2 + i * 18; yb = ya + 18
        col = (255, 120, 20, 255) if i % 2 == 0 else (240, 240, 240, 255)
        d.polygon([(xa, ya - sa), (xb, yb - sb), (xb, yb + sb), (xa, ya + sa)], fill=col)
    d.line((x0, top, x0, bot), fill=(150, 158, 172, 255), width=20)
    waves(d, 735, 455, 90, 3, (255, 190, 50, 255), 30, 34)
    if not text:
        return im
    f = font(120)
    w = d.textlength("BETTY", font=f)
    d.text((S / 2 - w / 2 + 60, 650), "BETTY", font=f, fill=(255, 190, 50, 255))
    return im

if "--ico" in sys.argv:
    big, small = concept_c(True), concept_c(False)
    imgs = [(small if sz <= 48 else big).resize((sz, sz), Image.LANCZOS) for sz in (256, 128, 64, 48, 32, 24, 16)]
    imgs[0].save(os.path.join(OUT, "sc_betty.ico"), sizes=[(i.width, i.height) for i in imgs], append_images=imgs[1:])
    big.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, "sc_betty.png"))
    small.resize((64, 64), Image.LANCZOS).save(os.path.join(OUT, "sc_betty_64.png"))
    print("icon written"); sys.exit()
concepts = {"A": concept_a(), "B": concept_b(), "C": concept_c()}
sheet = Image.new("RGBA", (3 * 300 + 4 * 20, 300 + 120), (40, 40, 48, 255))
sd = ImageDraw.Draw(sheet)
for i, (k, im) in enumerate(concepts.items()):
    im.resize((256, 256), Image.LANCZOS).save(os.path.join(OUT, f"concept_{k}.png"))
    x = 20 + i * 320
    sheet.alpha_composite(im.resize((300, 300), Image.LANCZOS), (x, 10))
    for j, sz in enumerate((48, 32, 16)):
        sheet.alpha_composite(im.resize((sz, sz), Image.LANCZOS), (x + 20 + j * 80, 330 + (48 - sz) // 2))
    sd.text((x + 270, 340), k, font=font(40), fill=(255, 255, 255, 255))
sheet.save(os.path.join(OUT, "concepts.png"))
print("ok")
