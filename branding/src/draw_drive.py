"""Draw an original HD hard-drive icon (1024x1024, transparent) with Pillow.

Usage: python draw_drive.py OUT.png PREVIEW.png
"""
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops

SS = 4                      # supersampling factor
N = 1024 * SS               # working canvas


def s(v):                   # scale design units (1024 grid) to working canvas
    return int(round(v * SS))


def vgrad(w, h, top, bottom):
    g = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(g)
    for y in range(h):
        t = y / max(h - 1, 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(4))
        d.line([(0, y), (w, y)], fill=c)
    return g


def paste_masked(canvas, fill, mask):
    canvas.alpha_composite(Image.composite(fill, Image.new("RGBA", fill.size, (0, 0, 0, 0)), mask))


def main(out, preview):
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))

    # geometry (1024 design grid): body is ~1.9:1 like the reference
    L, R = 80, 944              # front panel left/right
    TOP_Y, FRONT_Y, BOT_Y = 300, 470, 724
    INSET = 120                 # how far the top face's back edge is inset
    RAD = 34

    # soft drop shadow
    sh = Image.new("L", (N, N), 0)
    ImageDraw.Draw(sh).rounded_rectangle([s(L + 20), s(BOT_Y - 40), s(R - 20), s(BOT_Y + 36)], s(40), fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(s(26)))
    img.alpha_composite(Image.merge("RGBA", (sh.point(lambda _: 0),) * 3 + (sh,)))

    # top face (trapezoid), light metal gradient
    top_mask = Image.new("L", (N, N), 0)
    ImageDraw.Draw(top_mask).polygon(
        [(s(L + INSET), s(TOP_Y)), (s(R - INSET), s(TOP_Y)), (s(R), s(FRONT_Y + 10)), (s(L), s(FRONT_Y + 10))], fill=255)
    top_mask = ImageChops.multiply(top_mask, top_mask.filter(ImageFilter.GaussianBlur(s(1))))
    paste_masked(img, vgrad(N, N, (248, 249, 251, 255), (206, 209, 215, 255)), top_mask)
    # thin bright rim along the back edge of the top face
    ImageDraw.Draw(img).line([(s(L + INSET + 4), s(TOP_Y + 3)), (s(R - INSET - 4), s(TOP_Y + 3))],
                             fill=(255, 255, 255, 230), width=s(5))

    # front bezel (light frame)
    bezel = Image.new("L", (N, N), 0)
    ImageDraw.Draw(bezel).rounded_rectangle([s(L), s(FRONT_Y), s(R), s(BOT_Y)], s(RAD), fill=255)
    paste_masked(img, vgrad(N, N, (236, 238, 242, 255), (168, 172, 180, 255)), bezel)

    # front panel (dark), inset inside the bezel
    B = 14
    panel = Image.new("L", (N, N), 0)
    ImageDraw.Draw(panel).rounded_rectangle([s(L + B), s(FRONT_Y + B), s(R - B), s(BOT_Y - B)], s(RAD - 10), fill=255)
    pw = vgrad(N, N, (0, 0, 0, 0), (0, 0, 0, 0))
    grad = vgrad(N, s(BOT_Y - FRONT_Y), (92, 94, 100, 255), (34, 35, 39, 255))
    pw.paste(grad, (0, s(FRONT_Y)))
    paste_masked(img, pw, panel)

    # glossy highlight on the upper part of the panel
    gloss = Image.new("L", (N, N), 0)
    ImageDraw.Draw(gloss).rounded_rectangle([s(L + B + 6), s(FRONT_Y + B + 6), s(R - B - 6), s(FRONT_Y + 95)], s(20), fill=40)
    gloss = gloss.filter(ImageFilter.GaussianBlur(s(6)))
    img.alpha_composite(Image.merge("RGBA", (gloss.point(lambda _: 255),) * 3 + (gloss,)))

    # green LED with glow
    cx, cy, r = 205, 600, 30
    glow = Image.new("L", (N, N), 0)
    ImageDraw.Draw(glow).ellipse([s(cx - r * 2.2), s(cy - r * 2.2), s(cx + r * 2.2), s(cy + r * 2.2)], fill=170)
    glow = glow.filter(ImageFilter.GaussianBlur(s(22)))
    img.alpha_composite(Image.merge("RGBA", (glow.point(lambda _: 40), glow.point(lambda _: 255), glow.point(lambda _: 70), glow)))
    d = ImageDraw.Draw(img)
    steps = 40
    for i in range(steps):                     # radial gradient: bright centre -> deeper green rim
        t = i / steps
        rr = r * (1 - t)
        c = (int(20 + 170 * t), int(170 + 85 * t), int(30 + 120 * t), 255)
        d.ellipse([s(cx - rr), s(cy - rr), s(cx + rr), s(cy + rr)], fill=c)
    d.ellipse([s(cx - r * 0.45), s(cy - r * 0.65), s(cx + r * 0.05), s(cy - r * 0.2)], fill=(255, 255, 255, 170))

    out_img = img.resize((1024, 1024), Image.LANCZOS)
    out_img.save(out)

    sizes = [256, 64, 48, 32, 16]
    W = sum(sizes) + 10 * (len(sizes) + 1)
    pv = Image.new("RGBA", (W, 540), (255, 255, 255, 255))
    pv.paste((40, 40, 40, 255), (0, 270, W, 540))
    for row in (0, 1):
        x = 10
        for sz in sizes:
            pv.alpha_composite(out_img.resize((sz, sz), Image.LANCZOS), (x, row * 270 + 7 + (256 - sz) // 2))
            x += sz + 10
    pv.save(preview)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
