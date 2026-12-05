import os
OUT_ROOT = os.environ.get("VLC_SKIN_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build"))
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import *
from PIL import Image, ImageDraw, ImageFilter, ImageFont
def shadow(canvas, im, x, y, r=20):
    sh = Image.new("RGBA", canvas.size, (0,0,0,0))
    a = im.getchannel("A").point(lambda v: 255 if v>0 else 0)
    sh.paste((0,0,0,255), (x, y+10), a)
    sh.putalpha(sh.getchannel("A").point(lambda v: min(v,110)))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(r)))
    canvas.alpha_composite(im, (x, y))
for n in THEMES:
    st = state(n)
    full = render_layout(n,"main_window","full_layout",st=st)
    pl = render_layout(n,"playlist_window","pl_layout",380,600,st=st)
    mini = render_layout(n,"main_window","mini_layout",st=state(n, **{"vlc.hasVout":False}))
    fsc_bg = fake_video(900, 250).convert("RGBA")
    fsc_bg.alpha_composite(render_layout(n,"fullscreenController","fsc_layout",st=st), (30, 100))
    m = Image.new("L", fsc_bg.size, 0); ImageDraw.Draw(m).rounded_rectangle((0,0,fsc_bg.width-1,fsc_bg.height-1), 18, fill=255)
    fsc_bg.putalpha(m)
    Wc, Hc = 60+900+30+572+60, 70+640+60+250+60
    dark_bg = n == "Light"
    c = Image.new("RGBA", (Wc, Hc), ((40,42,58) if dark_bg else (226,228,238))+(255,))
    shadow(c, full, 60, 70); shadow(c, pl, 990, 70)
    shadow(c, fsc_bg, 60, 770); shadow(c, mini, 990, 770+76)
    d = ImageDraw.Draw(c)
    tc = (235,238,255) if dark_bg else (40,42,58); lab = (170,175,200) if dark_bg else (95,100,125)
    d.text((60, 22), f"VLC · {n}", font=ImageFont.truetype(FONT_B, 24), fill=tc)
    f2 = ImageFont.truetype(FONT_R, 14)
    d.text((60, 744), "Full-screen controls", font=f2, fill=lab)
    d.text((990, 744+76), "Mini player", font=f2, fill=lab)
    d.text((990, 44), "Playlist", font=f2, fill=lab)
    c.convert("RGB").save(f"{OUT_ROOT}/VLC-2026-{n}-preview.png")
