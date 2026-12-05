"""VLC 2026 skin generator: images + theme.xml + .vlt for several color themes."""
import os
OUT_ROOT = os.environ.get("VLC_SKIN_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build"))

import os, shutil, tarfile, sys
from xml.sax.saxutils import quoteattr
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

S = 4
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

THEMES = {
    "Aurora": dict(top=(22, 20, 38), bot=(10, 12, 22), a1=(139, 92, 246), a2=(34, 211, 238),
                   fg=(235, 238, 255), dim=(150, 155, 195), glass=(255, 255, 255), well=(13, 13, 24), dark=True),
    "Sunset": dict(top=(34, 18, 28), bot=(14, 10, 16), a1=(249, 115, 22), a2=(236, 72, 153),
                   fg=(255, 238, 232), dim=(200, 160, 165), glass=(255, 255, 255), well=(18, 11, 16), dark=True),
    "Neon":   dict(top=(12, 24, 20), bot=(6, 12, 10), a1=(34, 197, 94), a2=(190, 242, 100),
                   fg=(232, 255, 240), dim=(140, 190, 160), glass=(255, 255, 255), well=(7, 15, 12), dark=True),
    "Light":  dict(top=(248, 248, 252), bot=(231, 233, 243), a1=(124, 58, 237), a2=(37, 99, 235),
                   fg=(30, 32, 48), dim=(105, 110, 135), glass=(0, 0, 0), well=(240, 241, 247), dark=False),
}

# ---------------------------------------------------------------- helpers
def lerp(a, b, t): return tuple(int(round(a[i] + (b[i]-a[i])*t)) for i in range(3))
def hexc(c): return "#%02X%02X%02X" % c[:3]

def grad(w, h, c1, c2, horiz=True):
    if horiz:
        line = Image.new("RGB", (w, 1)); px = line.load()
        for x in range(w): px[x, 0] = lerp(c1, c2, x/max(1, w-1))
        return line.resize((w, h)).convert("RGBA")
    line = Image.new("RGB", (1, h)); px = line.load()
    for y in range(h): px[0, y] = lerp(c1, c2, y/max(1, h-1))
    return line.resize((w, h)).convert("RGBA")

def down(im, w, h): return im.resize((w, h), Image.LANCZOS)

def rrmask(w, h, r, inset=0):
    m = Image.new("L", (w*S, h*S), 0)
    ImageDraw.Draw(m).rounded_rectangle((inset*S, inset*S, (w-inset)*S-1, (h-inset)*S-1), r*S, fill=255)
    return down(m, w, h)

def colorize(mask, fill):
    """mask: L image; fill: color tuple or RGBA image same size"""
    if isinstance(fill, tuple):
        im = Image.new("RGBA", mask.size, fill[:3] + (255,))
    else:
        im = fill.copy()
    a = ImageChops.multiply(im.getchannel("A"), mask)
    im.putalpha(a)
    return im


class Skin:
    def __init__(self, name, t):
        self.name, self.t = name, t
        self.out = f"{OUT_ROOT}/{name}/skin"
        shutil.rmtree(self.out, ignore_errors=True); os.makedirs(self.out)
        self.bitmaps = []
        self.cache = {}

    def save(self, im, bid):
        im.save(os.path.join(self.out, bid + ".png"), optimize=True)
        if bid not in self.bitmaps: self.bitmaps.append(bid)
        self.cache[bid] = im
        return bid

    # ------------------------------------------------ icons (24-unit grid)
    def icon_mask(self, kind, size):
        s = size*S; u = s/24.0
        m = Image.new("L", (s, s), 0); d = ImageDraw.Draw(m)
        F = 255
        def P(*pts): d.polygon([(x*u, y*u) for x, y in pts], fill=F)
        def R(x0, y0, x1, y1, r=1.2): d.rounded_rectangle((x0*u, y0*u, x1*u, y1*u), r*u, fill=F)
        def O(x0, y0, x1, y1, r=2, w=2): d.rounded_rectangle((x0*u, y0*u, x1*u, y1*u), r*u, outline=F, width=int(w*u))
        def L(pts, w=2): d.line([(x*u, y*u) for x, y in pts], fill=F, width=int(w*u), joint="curve")
        def C(x, y, r): d.ellipse(((x-r)*u, (y-r)*u, (x+r)*u, (y+r)*u), fill=F)
        k = kind
        if k == "play": P((8.5, 5.5), (19, 12), (8.5, 18.5))
        elif k == "pause": R(7, 6, 10.5, 18); R(13.5, 6, 17, 18)
        elif k == "stop": R(7, 7, 17, 17, 2)
        elif k == "prev": R(5.5, 6.5, 7.8, 17.5, .8); P((18.5, 6.5), (9, 12), (18.5, 17.5))
        elif k == "next": R(16.2, 6.5, 18.5, 17.5, .8); P((5.5, 6.5), (15, 12), (5.5, 17.5))
        elif k in ("vol", "mute"):
            P((3.5, 9.5), (7.5, 9.5), (12, 5.5), (12, 18.5), (7.5, 14.5), (3.5, 14.5))
            if k == "vol":
                d.arc((10.5*u, 8*u, 16.5*u, 16*u), -55, 55, fill=F, width=int(1.8*u))
                d.arc((10.5*u, 5*u, 20.5*u, 19*u), -55, 55, fill=F, width=int(1.8*u))
            else:
                L([(15, 9), (21, 15)], 1.9); L([(21, 9), (15, 15)], 1.9)
        elif k == "full":
            for (x, y, dx, dy) in [(5, 5, 1, 1), (19, 5, -1, 1), (5, 19, 1, -1), (19, 19, -1, -1)]:
                L([(x+5*dx, y), (x, y), (x, y+5*dy)])
        elif k == "unfull":
            for (x, y, dx, dy) in [(10, 10, -1, -1), (14, 10, 1, -1), (10, 14, -1, 1), (14, 14, 1, 1)]:
                L([(x+5*dx, y), (x, y), (x, y+5*dy)])
        elif k == "list":
            for y in (7, 12, 17): R(4, y-1, 6.2, y+1.2, 1); R(8.8, y-1, 20, y+1.2, 1)
        elif k == "open": P((3.5, 6.5), (9.5, 6.5), (11.5, 8.5), (20.5, 8.5), (20.5, 18), (3.5, 18))
        elif k == "min": R(6, 11, 18, 13, 1)
        elif k == "max": O(6.5, 6.5, 17.5, 17.5, 2.2, 2)
        elif k == "restore": O(5, 9, 15, 19, 2, 1.8); L([(9, 6.5), (9.5, 5.5), (18, 5.5), (18.5, 6), (18.5, 14.5), (17.5, 15)], 1.8)
        elif k == "close": L([(7, 7), (17, 17)]); L([(17, 7), (7, 17)])
        elif k == "shuffle":
            L([(3.5, 7.5), (8, 7.5), (15, 16.5), (18, 16.5)], 1.9); L([(3.5, 16.5), (8, 16.5), (15, 7.5), (18, 7.5)], 1.9)
            P((17.5, 4.5), (21.5, 7.5), (17.5, 10.5)); P((17.5, 13.5), (21.5, 16.5), (17.5, 19.5))
        elif k in ("repeat", "repeat1"):
            L([(17, 7.5), (6.5, 7.5), (4.5, 9.5), (4.5, 13)], 1.9)
            L([(7, 16.5), (17.5, 16.5), (19.5, 14.5), (19.5, 11)], 1.9)
            P((16, 4.5), (20, 7.5), (16, 10.5)); P((8, 13.5), (4, 16.5), (8, 19.5))
            if k == "repeat1":
                f = ImageFont.truetype(FONT_B, int(8.5*u))
                d.text((12*u, 12.2*u), "1", font=f, fill=F, anchor="mm")
        elif k == "slower": P((11.5, 6.5), (3.5, 12), (11.5, 17.5)); P((20, 6.5), (12, 12), (20, 17.5))
        elif k == "faster": P((4, 6.5), (12, 12), (4, 17.5)); P((12.5, 6.5), (20.5, 12), (12.5, 17.5))
        elif k == "pin":
            R(8, 3.5, 16, 5.5, 1); P((9, 5), (15, 5), (16, 12), (8, 12)); R(5.5, 11.5, 18.5, 13.5, 1); L([(12, 13), (12, 20.5)], 1.8)
        elif k == "mini": O(3.5, 5.5, 20.5, 18.5, 2.2, 1.9); R(11.5, 11.5, 18, 16.3, 1)
        elif k == "expand":
            L([(6.5, 17.5), (17.5, 6.5)], 1.9); P((11, 5), (19, 5), (19, 13)); P((5, 11), (5, 19), (13, 19))
        elif k == "plus": R(11, 5, 13, 19, 1); R(5, 11, 19, 13, 1)
        elif k == "minus": R(5, 11, 19, 13, 1)
        elif k == "sort":
            R(4, 6, 20, 8, 1); R(4, 11, 15, 13, 1); R(4, 16, 10, 18, 1)
        elif k == "save": R(11, 4, 13, 13, 1); P((7.5, 10.5), (16.5, 10.5), (12, 15.5)); L([(4.5, 15), (4.5, 19.5), (19.5, 19.5), (19.5, 15)], 1.9)
        elif k == "load": R(11, 9, 13, 18, 1); P((7.5, 11.5), (16.5, 11.5), (12, 6.5)); L([(4.5, 15), (4.5, 19.5), (19.5, 19.5), (19.5, 15)], 1.9)
        elif k == "note":
            C(8, 17, 3); C(17, 15, 3); R(9.6, 5, 11.2, 17); R(18.6, 3.5, 20.2, 15)
            P((9.6, 5), (20.2, 3.5), (20.2, 7), (9.6, 8.5))
        return down(m, size, size)

    def button(self, bid, kind, size, active=False, rings=True):
        t = self.t
        for st in ("up", "over", "down"):
            im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            if st != "up" and rings:
                ring = Image.new("L", (size*S, size*S), 0)
                ImageDraw.Draw(ring).ellipse((0, 0, size*S-1, size*S-1), fill=255)
                a = (28 if st == "over" else 50) if t["dark"] else (18 if st == "over" else 34)
                im.alpha_composite(colorize(down(ring, size, size).point(lambda v: v*a//255), t["glass"]))
            m = self.icon_mask(kind, int(size*getattr(self, "icon_ratio", 0.70)))
            if active:
                fill = grad(m.size[0], m.size[1], t["a1"], t["a2"])
            else:
                fill = t["fg"] if st != "up" else lerp(t["fg"], t["dim"], .35)
            ic = colorize(m, fill)
            off = (size - m.size[0])//2
            im.alpha_composite(ic, (off, off))
            if active:  # small indicator dot
                dot = Image.new("L", (size*S, size*S), 0)
                ImageDraw.Draw(dot).ellipse((size*S/2-1.6*S, size*S-4.2*S, size*S/2+1.6*S, size*S-1*S), fill=255)
                im.alpha_composite(colorize(down(dot, size, size), t["a2"]))
            self.save(im, f"{bid}_{st}")
        return size

    def bigbutton(self, bid, kind, size, pad):
        t = self.t; tot = size + 2*pad
        for st in ("up", "over", "down"):
            im = Image.new("RGBA", (tot, tot), (0, 0, 0, 0))
            if pad and not getattr(self, "noglow", False):
                g = Image.new("L", (tot, tot), 0)
                ga = {"up": 95, "over": 160, "down": 120}[st] if t["dark"] else {"up": 70, "over": 120, "down": 90}[st]
                ImageDraw.Draw(g).ellipse((pad, pad+3, pad+size, pad+size+3), fill=ga)
                g = g.filter(ImageFilter.GaussianBlur(pad*0.55))
                im.alpha_composite(colorize(g, t["a1"]))
            c1, c2 = t["a1"], t["a2"]
            if st == "over": c1, c2 = lerp(c1, (255, 255, 255), .14), lerp(c2, (255, 255, 255), .14)
            if st == "down": c1, c2 = lerp(c1, (0, 0, 0), .18), lerp(c2, (0, 0, 0), .18)
            disc = Image.new("L", (size*S, size*S), 0); ImageDraw.Draw(disc).ellipse((0, 0, size*S-1, size*S-1), fill=255)
            im.alpha_composite(colorize(down(disc, size, size), grad(size, size, c1, c2)), (pad, pad))
            m = self.icon_mask(kind, int(size*getattr(self, "big_icon_ratio", 0.62)))
            off = pad + (size - m.size[0])//2
            im.alpha_composite(colorize(m, (255, 255, 255)), (off + (1 if kind == "play" else 0), off))
            self.save(im, f"{bid}_{st}")
        return tot

    def knob(self):
        t = self.t; size = 16
        for st in ("up", "over", "down"):
            m = Image.new("RGBA", (size*S, size*S), (0, 0, 0, 0)); d = ImageDraw.Draw(m)
            c = size*S/2
            if st != "up": d.ellipse((0, 0, size*S-1, size*S-1), fill=t["a2"] + (70,))
            r = size*S*(0.29 if st == "up" else 0.36)
            if not t["dark"]: d.ellipse((c-r-S, c-r-S, c+r+S, c+r+S), fill=(0, 0, 0, 45))
            d.ellipse((c-r, c-r, c+r, c+r), fill=(255, 255, 255, 255))
            self.save(down(m, size, size), f"knob_{st}")

    def slider_bg(self, bid, w, frames=100, h=16, th=4):
        t = self.t
        sheet = Image.new("RGBA", (w, h*frames), (0, 0, 0, 0))
        y0 = (h-th)/2
        track = Image.new("L", (w*S, th*S), 0)
        ImageDraw.Draw(track).rounded_rectangle((0, 0, w*S-1, th*S-1), th*S//2, fill=255)
        track = down(track, w, th)
        trackc = colorize(track.point(lambda v: v*(45 if t["dark"] else 35)//255), t["glass"])
        full = grad(w, th, t["a1"], t["a2"])
        for i in range(frames):
            fr = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            fr.alpha_composite(trackc, (0, int(y0)))
            fw = int(round((w-8) * i/(frames-1))) + 8
            fm = Image.new("L", (w*S, th*S), 0)
            ImageDraw.Draw(fm).rounded_rectangle((0, 0, fw*S-1, th*S-1), th*S//2, fill=255)
            fr.alpha_composite(colorize(down(fm, w, th), full), (0, int(y0)))
            sheet.alpha_composite(fr, (0, i*h))
        self.save(sheet, bid)

    # ------------------------------------------------ surfaces
    def body(self, w, h, r=22):
        t = self.t
        im = grad(w, h, t["top"], t["bot"], horiz=False)
        ov = Image.new("RGBA", (w*S, h*S), (0, 0, 0, 0))
        ImageDraw.Draw(ov).rounded_rectangle((S//2, S//2, w*S-S//2-1, h*S-S//2-1), r*S,
                                             outline=t["glass"] + (34 if t["dark"] else 30,), width=S)
        im.alpha_composite(down(ov, w, h))
        im.putalpha(ImageChops.multiply(im.getchannel("A"), rrmask(w, h, r)))
        return im

    def glass_panel(self, w, h, r, alpha_fill, alpha_line, base=None):
        t = self.t
        im = Image.new("RGBA", (w*S, h*S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        fill = (base + (alpha_fill,)) if base else t["glass"] + (alpha_fill,)
        d.rounded_rectangle((0, 0, w*S-1, h*S-1), r*S, fill=fill, outline=t["glass"] + (alpha_line,), width=S)
        return down(im, w, h)

    def nine(self, prefix, im, c):
        """cut into 9 pieces with corner size c; returns dict of piece -> (bid, x, y, w, h) relative"""
        w, h = im.size
        boxes = {"tl": (0, 0, c, c), "t": (c, 0, w-c, c), "tr": (w-c, 0, w, c),
                 "l": (0, c, c, h-c), "c": (c, c, w-c, h-c), "r": (w-c, c, w, h-c),
                 "bl": (0, h-c, c, h), "b": (c, h-c, w-c, h), "br": (w-c, h-c, w, h)}
        res = {}
        for k, b in boxes.items():
            bid = self.save(im.crop(b), f"{prefix}_{k}")
            res[k] = (bid, b[0], b[1], b[2]-b[0], b[3]-b[1])
        return res

    def three(self, prefix, im, c):
        w, h = im.size
        boxes = {"l": (0, 0, c, h), "m": (c, 0, w-c, h), "r": (w-c, 0, w, h)}
        return {k: (self.save(im.crop(b), f"{prefix}_{k}"), b[0], b[1], b[2]-b[0], b[3]-b[1]) for k, b in boxes.items()}

    def glow(self, bid, w, h, blobs, clip=None):
        g = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
        for (box, col, a) in blobs: d.ellipse(box, fill=col + (a,))
        g = g.filter(ImageFilter.GaussianBlur(60))
        if clip is not None:
            g.putalpha(ImageChops.multiply(g.getchannel("A"), clip))
        return self.save(g, bid)


# ---------------------------------------------------------------- element model
NINE_ANCH = {"tl": ("lefttop", "lefttop"), "t": ("lefttop", "righttop"), "tr": ("righttop", "righttop"),
             "l": ("lefttop", "leftbottom"), "c": ("lefttop", "rightbottom"), "r": ("righttop", "rightbottom"),
             "bl": ("leftbottom", "leftbottom"), "b": ("leftbottom", "rightbottom"), "br": ("rightbottom", "rightbottom")}

def E(tag, children=None, **a):
    return {"tag": tag, "a": a, "children": children or []}

def anch(lt, rb): return {"lefttop": lt, "rightbottom": rb}

def xml_el(e, ind):
    attrs = " ".join(f'{k}={quoteattr(str(v))}' for k, v in e["a"].items() if v is not None)
    pad = "  "*ind
    if e["children"]:
        inner = "".join(xml_el(c, ind+1) for c in e["children"])
        return f"{pad}<{e['tag']} {attrs}>\n{inner}{pad}</{e['tag']}>\n"
    return f"{pad}<{e['tag']} {attrs}/>\n"


def build(name):
    t = THEMES[name]; sk = Skin(name, t)
    fg, dim = hexc(t["fg"]), hexc(t["dim"])
    sk.knob()

    # ---------- shared buttons
    for k in ("open", "stop", "vol", "mute", "list", "full", "mini", "shuffle", "repeat"):
        sk.button(k, k, 34)
    sk.button("shuffle_on", "shuffle", 34, active=True)
    sk.button("repeat_on", "repeat", 34, active=True)
    sk.button("repeat1_on", "repeat1", 34, active=True)
    sk.button("list_on", "list", 34, active=True)
    for k in ("prev", "next"): sk.button(k, k, 38)
    for k in ("slower", "faster"): sk.button(k, k, 30)
    for k in ("min", "max", "restore", "close", "pin", "expand"): sk.button("t" + k, k, 28)
    sk.button("tpin_on", "pin", 28, active=True)
    for k in ("plus", "minus", "sort", "load", "save"): sk.button("p" + k, k, 30)
    BIG = sk.bigbutton("bplay", "play", 50, 12); sk.bigbutton("bpause", "pause", 50, 12)
    MB = sk.bigbutton("mplay", "play", 40, 8); sk.bigbutton("mpause", "pause", 40, 8)

    # no-art placeholder
    na = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    disc = Image.new("L", (170*S, 170*S), 0); ImageDraw.Draw(disc).ellipse((0, 0, 170*S-1, 170*S-1), fill=255)
    g = Image.new("L", (512, 512), 0); ImageDraw.Draw(g).ellipse((150, 160, 362, 372), fill=120)
    na.alpha_composite(colorize(g.filter(ImageFilter.GaussianBlur(40)), t["a1"]))
    na.alpha_composite(colorize(down(disc, 170, 170), grad(170, 170, t["a1"], t["a2"])), (171, 171))
    na.alpha_composite(colorize(sk.icon_mask("note", 96), (255, 255, 255)), (208, 210))
    sk.save(na, "noart")

    def btn(bid, x, y, action, tip, lt="lefttop", rb=None, **kw):
        return E("Button", x=x, y=y, up=f"{bid}_up", over=f"{bid}_over", down=f"{bid}_down",
                 action=action, tooltiptext=tip, lefttop=lt, rightbottom=rb or lt, **kw)

    def chk(b1, b2, x, y, state, a1, a2, t1, t2, lt="lefttop", rb=None, **kw):
        return E("Checkbox", x=x, y=y, up1=f"{b1}_up", over1=f"{b1}_over", down1=f"{b1}_down",
                 up2=f"{b2}_up", over2=f"{b2}_over", down2=f"{b2}_down", state=state,
                 action1=a1, action2=a2, tooltiptext1=t1, tooltiptext2=t2, lefttop=lt, rightbottom=rb or lt, **kw)

    def slider(bgid, x, y, w, value, tip, lt="lefttop", rb=None):
        return E("Slider", [E("SliderBackground", image=bgid, nbhoriz=1, nbvert=100, padhoriz=0, padvert=0)],
                 x=x, y=y, up="knob_up", over="knob_over", down="knob_down",
                 points=f"(8,8),({w-8},8)", thickness=16, value=value, tooltiptext=tip, lefttop=lt, rightbottom=rb or lt)

    def text(x, y, w, txt, color, font="f", align="left", lt="lefttop", rb=None, **kw):
        return E("Text", x=x, y=y, width=w, font=font, text=txt, color=color, alignment=align,
                 focus="false", lefttop=lt, rightbottom=rb or lt, **kw)

    def img(bid, x, y, lt="lefttop", rb=None, **kw):
        return E("Image", x=x, y=y, image=bid, lefttop=lt, rightbottom=rb or lt, **kw)

    def nine_els(pieces, ox, oy, action=None):
        out = []
        for k, (bid, x, y, w, h) in pieces.items():
            lt, rb = NINE_ANCH[k]
            out.append(img(bid, ox+x, oy+y, lt, rb, resize="scale" if k not in ("tl", "tr", "bl", "br") else None,
                           action=action))
        return out

    def repeat_ctl(x, y, lt="lefttop", rb=None):
        return [
            chk("repeat", "repeat_on", x, y, "playlist.isLoop", "playlist.setLoop(true)",
                "playlist.setLoop(false);playlist.setRepeat(true)", "Repeat: off", "Repeat: all",
                lt, rb, visible="not playlist.isRepeat"),
            btn("repeat1_on", x, y, "playlist.setRepeat(false)", "Repeat: one", lt, rb, visible="playlist.isRepeat"),
        ]

    windows = []

    # ================================================================ MAIN FULL LAYOUT
    W, H = 860, 600
    VX, VY, VW, VH = 14, 46, W-28, H-46-134
    PY = H-124; PH_ = 112
    body = sk.nine("body", sk.body(W, H), 26)
    els = nine_els(body, 0, 0, action="move")
    # glows
    ga = 85 if t["dark"] else 40
    clip_bl = rrmask(W, H, 22, 1).crop((0, H-280, 380, H))
    clip_br = rrmask(W, H, 22, 1).crop((W-380, H-280, W, H))
    sk.glow("glow_bl", 380, 280, [((-60, 150, 300, 420), t["a1"], ga)], clip_bl)
    sk.glow("glow_br", 380, 280, [((80, 160, 440, 420), t["a2"], int(ga*.8))], clip_br)
    sk.glow("glow_top", 480, 170, [((60, -120, 420, 70), lerp(t["a1"], t["a2"], .4), int(ga*.6))])
    els += [img("glow_bl", 0, H-280, "leftbottom", "leftbottom", action="move"),
            img("glow_br", W-380, H-280, "rightbottom", "rightbottom", action="move"),
            img("glow_top", (W-480)//2, 0, "lefttop", "lefttop", xkeepratio="true", action="move")]
    # logo
    lg = Image.new("RGBA", (130, 20), (0, 0, 0, 0)); d = ImageDraw.Draw(lg)
    dm = Image.new("L", (48, 48), 0); ImageDraw.Draw(dm).ellipse((0, 0, 47, 47), fill=255)
    lg.alpha_composite(colorize(down(dm, 12, 12), grad(12, 12, t["a1"], t["a2"])), (2, 4))
    d.text((22, 1), "VLC", font=ImageFont.truetype(FONT_B, 13), fill=t["fg"])
    d.text((56, 1), "·  2026", font=ImageFont.truetype(FONT_R, 13), fill=t["dim"])
    sk.save(lg, "logo")
    els.append(img("logo", 18, 13, action="move"))
    els.append(text(150, 15, W-150-152, "$N", fg, font="fb", lt="lefttop", rb="righttop", scrolling="auto"))
    els += [
        chk("tpin", "tpin_on", W-144, 9, "vlc.isOnTop", "vlc.onTop()", "vlc.onTop()", "Always on top", "Always on top: on", "righttop"),
        btn("tmin", W-112, 9, "vlc.minimize()", "Minimize", "righttop"),
        chk("tmax", "trestore", W-80, 9, "main_window.isMaximized", "main_window.maximize()",
            "main_window.unmaximize()", "Maximize", "Restore", "righttop"),
        btn("tclose", W-48, 9, "vlc.quit()", "Close", "righttop"),
    ]
    # video well
    well = Image.new("RGBA", (VW+4, VH+4), (0, 0, 0, 0))
    well.alpha_composite(sk.glass_panel(VW+4, VH+4, 14, 255, 30 if t["dark"] else 40, base=(0, 0, 0)))
    wp = sk.nine("well", well, 18)
    els += nine_els(wp, VX-2, VY-2)
    els.append(img("noart", VX, VY, "lefttop", "rightbottom", width=VW, height=VH, resize="scale2", art="true",
                   visible="not vlc.hasVout"))
    els.append(E("Video", x=VX, y=VY, width=VW, height=VH, autoresize="false", lefttop="lefttop", rightbottom="rightbottom"))
    # control panel
    pan = sk.three("panel", sk.glass_panel(W-28, PH_, 16, 12 if t["dark"] else 8, 22 if t["dark"] else 26), 24)
    for k, (bid, x, y, w, h) in pan.items():
        lt, rb = {"l": ("leftbottom", "leftbottom"), "m": ("leftbottom", "rightbottom"), "r": ("rightbottom", "rightbottom")}[k]
        els.append(img(bid, 14+x, PY+y, lt, rb, resize="scale" if k == "m" else None, action="move"))
    # seek
    SW = W-192
    sk.slider_bg("seek_bg", SW)
    els += [text(22, PY+10, 66, "$T", fg, align="right", lt="leftbottom"),
            slider("seek_bg", 96, PY+9, SW, "time", "$T / $D", "leftbottom", "rightbottom"),
            text(W-88, PY+10, 66, "-$L", dim, lt="rightbottom", help="Total: $D")]
    CY = H-56
    # left group
    LB = "leftbottom"
    els += [btn("open", 26, CY-17, "dialogs.file()", "Open media", LB),
            btn("stop", 64, CY-17, "vlc.stop()", "Stop", LB),
            chk("shuffle", "shuffle_on", 108, CY-17, "playlist.isRandom", "playlist.setRandom(true)",
                "playlist.setRandom(false)", "Shuffle: off", "Shuffle: on", LB)]
    els += repeat_ctl(146, CY-17, LB)
    els += [btn("slower", 194, CY-15, "vlc.slower()", "Slower", LB),
            text(224, CY-7, 44, "$Rx", dim, align="center", lt=LB),
            btn("faster", 268, CY-15, "vlc.faster()", "Faster", LB)]
    # center panel
    cpw = 38+6+BIG+6+38
    els.append(E("Panel", [
        btn("prev", 0, (BIG-38)//2, "playlist.previous()", "Previous"),
        chk("bplay", "bpause", 44, 0, "vlc.isPlaying", "vlc.play()", "vlc.pause()", "Play", "Pause"),
        btn("next", 44+BIG+6, (BIG-38)//2, "playlist.next()", "Next"),
    ], x=(W-cpw)//2, y=CY-BIG//2, width=cpw, height=BIG, lefttop="leftbottom", rightbottom="leftbottom", xkeepratio="true"))
    # right group
    RB = "rightbottom"
    VOLW = 100
    sk.slider_bg("vol_bg", VOLW)
    els += [chk("vol", "mute", W-286, CY-17, "vlc.isMute", "vlc.mute()", "vlc.mute()", "Mute", "Unmute", RB),
            slider("vol_bg", W-250, CY-8, VOLW, "volume", "Volume $V%", RB),
            chk("list", "list_on", W-140, CY-17, "playlist_window.isVisible", "playlist_window.show()",
                "playlist_window.hide()", "Show playlist", "Hide playlist", RB),
            btn("mini", W-100, CY-17, "main_window.setLayout(mini_layout)", "Mini player", RB),
            btn("full", W-60, CY-17, "vlc.fullscreen()", "Full screen", RB)]
    # resize handles
    grip = Image.new("RGBA", (14, 14), (0, 0, 0, 0)); gd = ImageDraw.Draw(grip)
    for (x, y) in [(10, 2), (6, 6), (10, 6), (2, 10), (6, 10), (10, 10)]:
        gd.ellipse((x, y, x+2, y+2), fill=t["dim"] + (170,))
    sk.save(grip, "grip")
    sk.save(Image.new("RGBA", (6, 40), t["glass"] + (2,)), "edge_v")
    sk.save(Image.new("RGBA", (40, 6), t["glass"] + (2,)), "edge_h")
    els += [img("edge_v", W-6, 40, "righttop", "rightbottom", width=6, height=H-80, resize="scale", action="resizeE"),
            img("edge_h", 40, H-6, "leftbottom", "rightbottom", width=W-80, height=6, resize="scale", action="resizeS"),
            img("grip", W-20, H-20, RB, RB, action="resizeSE")]
    full_layout = E("Layout", [E("Group", els, x=0, y=0)], id="full_layout", width=W, height=H,
                    minwidth=780, minheight=440, maxwidth=7680, maxheight=4320)

    # ================================================================ MINI LAYOUT
    MW, MH = 528, 88
    mb = sk.body(MW, MH, 20)
    mg = Image.new("RGBA", (MW, MH), (0, 0, 0, 0)); md = ImageDraw.Draw(mg)
    md.ellipse((-80, 20, 220, 200), fill=t["a1"] + (ga,)); md.ellipse((340, 30, 620, 220), fill=t["a2"] + (int(ga*.7),))
    mg = mg.filter(ImageFilter.GaussianBlur(40))
    mg.putalpha(ImageChops.multiply(mg.getchannel("A"), rrmask(MW, MH, 20, 1)))
    mb.alpha_composite(mg)
    sk.save(mb, "mini_bg")
    thumb = sk.glass_panel(60, 60, 12, 255, 30, base=(0, 0, 0)); sk.save(thumb, "thumb_bg")
    sk.slider_bg("mseek_bg", 252)
    mels = [img("mini_bg", 0, 0, action="move"),
            img("thumb_bg", 14, 14, action="move"),
            img("noart", 16, 16, width=56, height=56, resize="scale2", art="true", action="move"),
            text(88, 15, 246, "$N", fg, font="fb", scrolling="auto"),
            text(88, 35, 246, "$T  /  $D", dim),
            slider("mseek_bg", 84, 54, 252, "time", "$T / $D"),
            btn("prev", 348, (MH-38)//2, "playlist.previous()", "Previous"),
            chk("mplay", "mpause", 388, (MH-MB)//2, "vlc.isPlaying", "vlc.play()", "vlc.pause()", "Play", "Pause"),
            btn("next", 388+MB+2, (MH-38)//2, "playlist.next()", "Next"),
            btn("texpand", MW-40, 12, "main_window.setLayout(full_layout)", "Back to full player"),
            btn("tclose", MW-40, MH-40, "vlc.quit()", "Close")]
    mini_layout = E("Layout", [E("Group", mels, x=0, y=0)], id="mini_layout", width=MW, height=MH)

    windows.append(E("Window", [full_layout, mini_layout], id="main_window", x=120, y=80, visible="true",
                     dragdrop="true", playondrop="true"))

    # ================================================================ PLAYLIST WINDOW
    PW, PHh = 380, 540
    pb = sk.nine("plbody", sk.body(PW, PHh), 26)
    pels = nine_els(pb, 0, 0, action="move")
    pels += [text(20, 16, 200, "Playlist", fg, font="fb"),
             btn("tclose", PW-46, 10, "playlist_window.hide()", "Close", "righttop")]
    LX, LY, LW, LH = 14, 48, PW-28, PHh-48-64
    lw = sk.glass_panel(LW, LH, 14, 255, 24 if t["dark"] else 34, base=t["well"])
    pels += nine_els(sk.nine("plwell", lw, 18), LX, LY)
    TRX, TRY, TRH = PW-30, LY+12, LH-24
    tr = Image.new("RGBA", (4, 40), t["glass"] + (30 if t["dark"] else 25,)); sk.save(tr, "sbtrack")
    sbk = Image.new("RGBA", (12*S, 34*S), (0, 0, 0, 0))
    ImageDraw.Draw(sbk).rounded_rectangle((3*S, 0, 9*S-1, 34*S-1), 3*S, fill=lerp(t["a1"], t["a2"], .5) + (230,))
    sk.save(down(sbk, 12, 34), "sbknob")
    pels.append(img("sbtrack", TRX, TRY, "righttop", "rightbottom", width=4, height=TRH, resize="scale"))
    sel = lerp(t["well"], t["a1"], .35)
    pels.append(E("Playtree",
                  [E("Slider", id="pl_slider", x=TRX-4, y=TRY, up="sbknob", down="sbknob", over="sbknob",
                     points=f"(6,{TRH-17}),(6,17)", thickness=12, lefttop="righttop", rightbottom="rightbottom")],
                  id="playtree", x=LX+10, y=LY+10, width=LW-20-26, height=LH-20, font="f",
                  flat="true", fgcolor=dim, playcolor=hexc(t["a2"] if t["dark"] else t["a1"]),
                  selcolor=hexc(sel), bgcolor1=hexc(t["well"]), bgcolor2=hexc(t["well"]),
                  lefttop="lefttop", rightbottom="rightbottom"))
    BY = PHh-48
    pels += [btn("pplus", 18, BY, "playlist.add()", "Add files", "leftbottom"),
             btn("pminus", 52, BY, "playlist.del()", "Remove selected", "leftbottom"),
             btn("psort", 86, BY, "playlist.sort()", "Sort", "leftbottom"),
             chk("shuffle", "shuffle_on", 128, BY-2, "playlist.isRandom", "playlist.setRandom(true)",
                 "playlist.setRandom(false)", "Shuffle: off", "Shuffle: on", "leftbottom")]
    pels += repeat_ctl(164, BY-2, "leftbottom")
    pels += [btn("pload", PW-104, BY, "playlist.load()", "Load playlist", "rightbottom"),
             btn("psave", PW-70, BY, "playlist.save()", "Save playlist", "rightbottom"),
             img("edge_v", PW-6, 40, "righttop", "rightbottom", width=6, height=PHh-80, resize="scale", action="resizeE"),
             img("edge_h", 40, PHh-6, "leftbottom", "rightbottom", width=PW-80, height=6, resize="scale", action="resizeS"),
             img("grip", PW-20, PHh-20, "rightbottom", "rightbottom", action="resizeSE")]
    pl_layout = E("Layout", [E("Group", pels, x=0, y=0)], id="pl_layout", width=PW, height=PHh,
                  minwidth=300, minheight=300, maxwidth=2000, maxheight=3000)
    windows.append(E("Window", [pl_layout], id="playlist_window", x=1000, y=80, visible="false", dragdrop="true",
                     playondrop="false"))

    # ================================================================ FULLSCREEN CONTROLLER
    FW, FH = 760, 124
    fb = sk.glass_panel(FW, FH, 22, 255, 40 if t["dark"] else 30, base=t["bot"])
    fg_ = Image.new("RGBA", (FW, FH), (0, 0, 0, 0)); fd = ImageDraw.Draw(fg_)
    fd.ellipse((-60, 40, 260, 260), fill=t["a1"] + (ga,)); fd.ellipse((520, 50, 820, 260), fill=t["a2"] + (int(ga*.7),))
    fg_ = fg_.filter(ImageFilter.GaussianBlur(40))
    fg_.putalpha(ImageChops.multiply(fg_.getchannel("A"), rrmask(FW, FH, 22, 1)))
    fb.alpha_composite(fg_)
    fb.putalpha(fb.getchannel("A").point(lambda v: min(v, 235)))
    sk.save(fb, "fsc_bg")
    sk.slider_bg("fseek_bg", FW-184)
    FCY = 82
    fels = [img("fsc_bg", 0, 0, action="move"),
            text(18, 15, 66, "$T", fg, align="right"),
            slider("fseek_bg", 92, 14, FW-184, "time", "$T / $D"),
            text(FW-88, 15, 70, "-$L", dim),
            chk("vol", "mute", 22, FCY-17, "vlc.isMute", "vlc.mute()", "vlc.mute()", "Mute", "Unmute"),
            slider("vol_bg", 60, FCY-8, VOLW, "volume", "Volume $V%"),
            btn("stop", 176, FCY-17, "vlc.stop()", "Stop"),
            btn("prev", (FW-cpw)//2, FCY-19, "playlist.previous()", "Previous"),
            chk("bplay", "bpause", (FW-cpw)//2+44, FCY-BIG//2, "vlc.isPlaying", "vlc.play()", "vlc.pause()", "Play", "Pause"),
            btn("next", (FW-cpw)//2+44+BIG+6, FCY-19, "playlist.next()", "Next"),
            btn("slower", FW-216, FCY-15, "vlc.slower()", "Slower"),
            text(FW-186, FCY-7, 44, "$Rx", dim, align="center"),
            btn("faster", FW-142, FCY-15, "vlc.faster()", "Faster"),
            btn("unfull", FW-60, FCY-17, "vlc.fullscreen()", "Exit full screen")]
    sk.button("unfull", "unfull", 34)
    fsc_layout = E("Layout", [E("Group", fels, x=0, y=0)], id="fsc_layout", width=FW, height=FH)
    windows.append(E("Window", [fsc_layout], id="fullscreenController", x=0, y=0, visible="false", dragdrop="false"))

    # ================================================================ write
    shutil.copy(FONT_R, sk.out); shutil.copy(FONT_B, sk.out)
    head = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE Theme PUBLIC "-//VideoLAN//DTD VLC Skins V2.0//EN" "skin.dtd">\n'
            '<Theme version="2.0" magnet="15" alpha="255" movealpha="235">\n'
            f'  <ThemeInfo name="VLC 2026 {name}" author="Claude" email="" webpage=""/>\n')
    bm = "".join(f'  <Bitmap id="{b}" file="{b}.png" alphacolor="#FF00FF"/>\n' for b in sk.bitmaps)
    fonts = '  <Font id="f" file="DejaVuSans.ttf" size="11"/>\n  <Font id="fb" file="DejaVuSans-Bold.ttf" size="12"/>\n'
    xml = head + bm + fonts + "".join(xml_el(w, 1) for w in windows) + "</Theme>\n"
    open(os.path.join(sk.out, "theme.xml"), "w").write(xml)
    vlt = f"{OUT_ROOT}/VLC-2026-{name}.vlt"
    with tarfile.open(vlt, "w:gz") as tf:
        for f in sorted(os.listdir(sk.out)): tf.add(os.path.join(sk.out, f), arcname=f)
    return sk, windows


if __name__ == "__main__":
    names = sys.argv[1:] or list(THEMES)
    import pickle
    for n in names:
        sk, wins = build(n)
        pickle.dump(wins, open(f"{OUT_ROOT}/{n}/windows.pkl", "wb"))
        print(n, len(sk.bitmaps), "bitmaps")
