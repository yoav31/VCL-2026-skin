"""Approximate renderer of the generated skins2 layouts (for visual QA)."""
import os
OUT_ROOT = os.environ.get("VLC_SKIN_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build"))

import sys, pickle, os
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build2 import THEMES, grad, lerp, FONT_R, FONT_B

def load(name):
    d = f"{OUT_ROOT}/{name}/skin"
    cache = {}
    def bmp(b):
        if b not in cache: cache[b] = Image.open(os.path.join(d, b + ".png")).convert("RGBA")
        return cache[b]
    return pickle.load(open(f"{OUT_ROOT}/{name}/windows.pkl", "rb")), bmp

def size_of(e, bmp):
    a = e["a"]; tag = e["tag"]
    if tag == "Image":
        im = bmp(a["image"]); w = int(a.get("width", im.width)); h = int(a.get("height", im.height)); return w, h
    if tag == "Button": return bmp(a["up"]).size
    if tag == "Checkbox": return bmp(a["up1"]).size
    if tag == "Text": return int(a["width"]), 18
    if tag == "Slider":
        bg = [c for c in e["children"] if c["tag"] == "SliderBackground"]
        if bg: im = bmp(bg[0]["a"]["image"]); return im.width, im.height // 100
        return bmp(a["up"]).size
    if tag in ("Video", "Playtree", "Panel"): return int(a["width"]), int(a["height"])
    return 0, 0

def corner(c, CW, CH, NW, NH):
    return ((NW-CW) if c.startswith("right") else 0, (NH-CH) if c.endswith("bottom") else 0)

def place(e, w, h, CW, CH, NW, NH):
    a = e["a"]; x, y = int(a.get("x", 0)), int(a.get("y", 0))
    lt, rb = a.get("lefttop", "lefttop"), a.get("rightbottom", "lefttop")
    d1, d2 = corner(lt, CW, CH, NW, NH), corner(rb, CW, CH, NW, NH)
    x0, y0, x1, y1 = x+d1[0], y+d1[1], x+w+d2[0], y+h+d2[1]
    if a.get("xkeepratio") == "true":
        x0 = round(x * (NW-w)/max(1, CW-w)); x1 = x0 + w
    if a.get("ykeepratio") == "true":
        y0 = round(y * (NH-h)/max(1, CH-h)); y1 = y0 + h
    return x0, y0, x1, y1

def truth(expr, st):
    if expr is None: return True
    expr = expr.strip()
    if expr.startswith("not "): return not truth(expr[4:], st)
    return st.get(expr, expr == "true")

def subst(s, st):
    for k, v in st["vars"].items(): s = s.replace(k, v)
    return s

def draw(canvas, els, ox, oy, CW, CH, NW, NH, bmp, st, theme):
    fr = ImageFont.truetype(FONT_R, 11); fb = ImageFont.truetype(FONT_B, 12)
    for e in els:
        a = e["a"]; tag = e["tag"]
        if tag == "Group":
            draw(canvas, e["children"], ox+int(a["x"]), oy+int(a["y"]), CW, CH, NW, NH, bmp, st, theme); continue
        if not truth(a.get("visible"), st): continue
        w, h = size_of(e, bmp)
        x0, y0, x1, y1 = place(e, w, h, CW, CH, NW, NH)
        X, Y, Wd, Ht = ox+x0, oy+y0, x1-x0, y1-y0
        if Wd <= 0 or Ht <= 0: continue
        if tag == "Panel":
            draw(canvas, e["children"], X, Y, w, h, Wd, Ht, bmp, st, theme); continue
        if tag == "Image":
            im = bmp(a["image"])
            if a.get("art") == "true" and st.get("art"):
                im = st["art"]
            if a.get("resize") == "scale2" or a.get("art") == "true":
                r = min(Wd/im.width, Ht/im.height); nw, nh = max(1, int(im.width*r)), max(1, int(im.height*r))
                canvas.alpha_composite(im.resize((nw, nh), Image.LANCZOS), (X+(Wd-nw)//2, Y+(Ht-nh)//2))
            else:
                if (Wd, Ht) != im.size:
                    if a.get("resize") == "scale":
                        im = im.resize((Wd, Ht), Image.BICUBIC)
                    else:
                        tile = Image.new("RGBA", (Wd, Ht))
                        for yy in range(0, Ht, im.height):
                            for xx in range(0, Wd, im.width): tile.paste(im, (xx, yy))
                        im = tile
                canvas.alpha_composite(im, (X, Y))
        elif tag == "Button":
            canvas.alpha_composite(bmp(a["up"]), (X, Y))
        elif tag == "Checkbox":
            canvas.alpha_composite(bmp(a["up2"] if truth(a["state"], st) else a["up1"]), (X, Y))
        elif tag == "Text":
            f = fb if a["font"] == "fb" else fr
            txt = subst(a["text"], st)
            c = tuple(int(a["color"][i:i+2], 16) for i in (1, 3, 5))
            dd = ImageDraw.Draw(canvas)
            tw = dd.textlength(txt, font=f)
            while tw > Wd and len(txt) > 3: txt = txt[:-2]; tw = dd.textlength(txt, font=f)
            tx = X if a["alignment"] == "left" else (X+Wd-tw if a["alignment"] == "right" else X+(Wd-tw)/2)
            dd.text((tx, Y), txt, font=f, fill=c)
        elif tag == "Slider":
            bg = [c for c in e["children"] if c["tag"] == "SliderBackground"]
            frac = st["sliders"].get(a.get("value"), .5)
            if bg:
                sheet = bmp(bg[0]["a"]["image"]); fh = sheet.height//100; i = int(frac*99)
                im = sheet.crop((0, i*fh, sheet.width, (i+1)*fh))
                if (Wd, Ht) != im.size: im = im.resize((Wd, Ht), Image.BICUBIC)
                canvas.alpha_composite(im, (X, Y))
            pts = [tuple(map(int, p.strip("()").split(","))) for p in a["points"].split("),(")]
            fx = Wd / w
            px = pts[0][0] + (pts[1][0]-pts[0][0])*frac
            py = pts[0][1] + (pts[1][1]-pts[0][1])*frac
            k = bmp(a["up"]); canvas.alpha_composite(k, (int(X + px*fx - k.width/2), int(Y + py*(Ht/h) - k.height/2)))
        elif tag == "Video":
            if st.get("video"):
                v = st["video"].resize((Wd, Ht))
                m = Image.new("L", (Wd, Ht), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, Wd-1, Ht-1), 12, fill=255)
                canvas.paste(v, (X, Y), m)
        elif tag == "Playtree":
            dd = ImageDraw.Draw(canvas)
            for i, item in enumerate(st["playlist"]):
                yy = Y + 4 + i*17
                if yy > Y+Ht-16: break
                col = a["fgcolor"]
                if i == st["playing"]: col = a["playcolor"]
                if i == st["selected"]:
                    dd.rectangle((X, yy-2, X+Wd, yy+14), fill=a["selcolor"])
                dd.text((X+4, yy), item, font=fr, fill=col)
            for c in e["children"]:
                draw(canvas, [c], ox, oy, CW, CH, NW, NH, bmp, {**st, "sliders": {None: 1.0}}, theme)

def render_layout(name, win_id, layout_id, NW=None, NH=None, st=None, bg=None):
    wins, bmp = load(name)
    win = [w for w in wins if w["a"]["id"] == win_id][0]
    lay = [l for l in win["children"] if l["a"]["id"] == layout_id][0]
    CW, CH = int(lay["a"]["width"]), int(lay["a"]["height"])
    NW, NH = NW or CW, NH or CH
    canvas = bg.copy() if bg is not None else Image.new("RGBA", (NW, NH), (0, 0, 0, 0))
    draw(canvas, lay["children"], 0, 0, CW, CH, NW, NH, bmp, st, THEMES[name])
    return canvas

def fake_video(w, h):
    im = grad(w, h, (255, 170, 110), (60, 40, 120), horiz=False)
    d = ImageDraw.Draw(im)
    d.ellipse((w*0.55, h*0.35, w*0.75, h*0.35+w*0.2), fill=(255, 220, 150))
    d.polygon([(0, h), (w*0.3, h*0.55), (w*0.55, h*0.8), (w*0.8, h*0.5), (w, h*0.75), (w, h)], fill=(30, 22, 50))
    d.polygon([(0, h), (w*0.2, h*0.75), (w*0.5, h), ], fill=(18, 14, 32))
    return im

def state(name, **kw):
    st = {"vlc.isPlaying": True, "vlc.hasVout": True, "playlist.isRandom": True, "playlist.isLoop": True,
          "playlist.isRepeat": False, "vlc.isMute": False, "vlc.isOnTop": False, "main_window.isMaximized": False,
          "playlist_window.isVisible": True, "video": fake_video(1280, 720),
          "vars": {"$N": "Sunset Drive – Official 4K Video.mkv", "$T": "1:04:12", "$D": "2:49:03",
                   "$L": "1:44:51", "$R": "1.25", "$V": "70"},
          "sliders": {"time": .38, "volume": .7},
          "playlist": ["01 – Sunset Drive.mkv", "02 – Night Ride.mp4", "03 – Neon Lights.mp3", "04 – Aurora.flac",
                       "05 – Deep Space Documentary.mkv", "06 – Lo-fi Beats Mix.mp3", "07 – Horizon.mp4",
                       "08 – City at Night.mkv", "09 – Ocean Waves.wav", "10 – Morning Coffee.mp3",
                       "11 – Interstellar Soundtrack.flac", "12 – Highway 2026.mkv"],
          "playing": 0, "selected": 3}
    st.update(kw); return st
