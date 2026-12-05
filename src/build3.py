"""VLC 2026 skin v3: every bitmap is pre-composited (opaque or fully transparent pixels only),
because skins2 does not alpha-blend overlapping images."""
import os
OUT_ROOT = os.environ.get("VLC_SKIN_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build"))

import os, shutil, tarfile, sys, pickle
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build2 import (THEMES, Skin, E, xml_el, grad, lerp, hexc, down, rrmask, colorize, S, FONT_R, FONT_B)


class Skin3(Skin):
    def __init__(self, name, t):
        super().__init__(name, t)
        self.raw = {}

    def save(self, im, bid):            # raw generators store only
        self.raw[bid] = im
        return bid

    def emit(self, im, bid):
        im.save(os.path.join(self.out, bid + ".png"), optimize=True)
        if bid not in self.bitmaps: self.bitmaps.append(bid)
        return bid


def binarize(im, thr=128):
    """window outline: alpha -> 0/255"""
    a = im.getchannel("A").point(lambda v: 255 if v >= thr else 0)
    out = im.copy(); out.putalpha(a); return out


def flat_on(raw, under, thr=6):
    """composite raw over 'under' (same size, opaque) and keep alpha binary"""
    base = under.copy().convert("RGBA"); base.putalpha(255)
    base.alpha_composite(raw)
    base.putalpha(raw.getchannel("A").point(lambda v: 255 if v >= thr else 0))
    return base


def fade_x(w, h, side, inner):
    """mask fading to 0 toward the inner edge (for glows in corner pieces)"""
    m = Image.new("L", (w, h), 255); px = m.load()
    for x in range(w):
        d = (w - 1 - x) if side == "left" else x          # distance to inner edge
        v = 255 if d >= inner else int(255 * (d / inner) ** 2)
        for y in range(h): px[x, y] = v
    return m


def build(name):
    t = THEMES[name]; sk = Skin3(name, t); sk.noglow = True; sk.icon_ratio = 0.92; sk.big_icon_ratio = 0.72
    fg, dim = hexc(t["fg"]), hexc(t["dim"])
    dark = t["dark"]
    MID = lerp(t["top"], t["bot"], 0.45)
    B, NB, SB, TB = 34, 38, 30, 28      # button sizes: regular, prev/next, small, title bar

    # ------------------------------------------------ raw control art
    sk.knob()
    for k in ("open", "stop", "vol", "mute", "list", "full", "mini", "shuffle", "repeat", "unfull"):
        sk.button(k, k, B)
    for k, src in (("shuffle_on", "shuffle"), ("repeat_on", "repeat"), ("repeat1_on", "repeat1"), ("list_on", "list")):
        sk.button(k, src, B, active=True)
    for k in ("prev", "next"): sk.button(k, k, NB)
    for k in ("slower", "faster"): sk.button(k, k, SB)
    for k in ("min", "max", "restore", "close", "pin", "expand"): sk.button("t" + k, k, TB)
    sk.button("tpin_on", "pin", TB, active=True)
    for k in ("plus", "minus", "sort", "load", "save"): sk.button("p" + k, k, SB)
    BIG = sk.bigbutton("bplay", "play", 50, 0); sk.bigbutton("bpause", "pause", 50, 0)
    MB = sk.bigbutton("mplay", "play", 40, 0); sk.bigbutton("mpause", "pause", 40, 0)

    # knob: crisp white disc (no translucent halo)
    for st, r in (("up", 0.30), ("over", 0.38), ("down", 0.38)):
        m = Image.new("L", (16*S, 16*S), 0); c = 8*S; rr = 16*S*r
        ImageDraw.Draw(m).ellipse((c-rr, c-rr, c+rr, c+rr), fill=255)
        sk.raw[f"knob_{st}"] = colorize(down(m, 16, 16), (255, 255, 255))

    # no-art placeholder, flattened on black
    na = Image.new("RGBA", (512, 512), (0, 0, 0, 255))
    g = Image.new("L", (512, 512), 0); ImageDraw.Draw(g).ellipse((150, 160, 362, 372), fill=120)
    na.alpha_composite(colorize(g.filter(ImageFilter.GaussianBlur(40)), t["a1"]))
    disc = Image.new("L", (170*S, 170*S), 0); ImageDraw.Draw(disc).ellipse((0, 0, 170*S-1, 170*S-1), fill=255)
    na.alpha_composite(colorize(down(disc, 170, 170), grad(170, 170, t["a1"], t["a2"])), (171, 171))
    na.alpha_composite(colorize(sk.icon_mask("note", 96), (255, 255, 255)), (208, 210))
    sk.emit(na, "noart")

    # ------------------------------------------------ helpers producing flattened controls
    def under(ref, x, y, w, h):
        return ref.crop((x, y, x+w, y+h))

    def fl(ref, raw_id, x, y, out_id):
        r = sk.raw[raw_id]
        return sk.emit(flat_on(r, under(ref, x, y, *r.size)), out_id)

    def btn(ref, pre, rid, x, y, action, tip, lt="lefttop", rb=None, ox=0, oy=0, **kw):
        ids = {st: fl(ref, f"{rid}_{st}", ox+x, oy+y, f"{pre}{rid}_{st}") for st in ("up", "over", "down")}
        return E("Button", x=x, y=y, up=ids["up"], over=ids["over"], down=ids["down"], action=action,
                 tooltiptext=tip, lefttop=lt, rightbottom=rb or lt, **kw)

    def chk(ref, pre, r1, r2, x, y, state, a1, a2, t1, t2, lt="lefttop", rb=None, ox=0, oy=0, **kw):
        i1 = {st: fl(ref, f"{r1}_{st}", ox+x, oy+y, f"{pre}{r1}_{st}") for st in ("up", "over", "down")}
        i2 = {st: fl(ref, f"{r2}_{st}", ox+x, oy+y, f"{pre}{r2}_{st}") for st in ("up", "over", "down")}
        return E("Checkbox", x=x, y=y, up1=i1["up"], over1=i1["over"], down1=i1["down"],
                 up2=i2["up"], over2=i2["over"], down2=i2["down"], state=state, action1=a1, action2=a2,
                 tooltiptext1=t1, tooltiptext2=t2, lefttop=lt, rightbottom=rb or lt, **kw)

    def slider(ref, pre, x, y, w, value, tip, lt="lefttop", rb=None):
        sk.slider_bg("_sb", w)
        sheet = sk.raw["_sb"]; h = 16
        out = Image.new("RGBA", sheet.size)
        u = under(ref, x, y, w, h)
        for i in range(100):
            out.paste(flat_on(sheet.crop((0, i*h, w, (i+1)*h)), u), (0, i*h))
        bgid = sk.emit(out, f"{pre}sbg")
        # knob flattened on the panel colour at this row (mid-track neighbourhood)
        kb = Image.new("RGBA", (16, 16), u.getpixel((w//2, 1))[:3] + (255,))
        ks = {st: sk.emit(flat_on(sk.raw[f"knob_{st}"], kb, thr=90), f"{pre}knob_{st}") for st in ("up", "over", "down")}
        return E("Slider", [E("SliderBackground", image=bgid, nbhoriz=1, nbvert=100, padhoriz=0, padvert=0)],
                 x=x, y=y, up=ks["up"], over=ks["over"], down=ks["down"], points=f"(8,8),({w-8},8)",
                 thickness=16, value=value, tooltiptext=tip, lefttop=lt, rightbottom=rb or lt)

    def text(x, y, w, txt, color, font="f", align="left", lt="lefttop", rb=None, **kw):
        return E("Text", x=x, y=y, width=w, font=font, text=txt, color=color, alignment=align,
                 focus="false", lefttop=lt, rightbottom=rb or lt, **kw)

    def img(bid, x, y, lt="lefttop", rb=None, **kw):
        return E("Image", x=x, y=y, image=bid, lefttop=lt, rightbottom=rb or lt, **kw)

    def repeat_ctl(ref, pre, x, y, lt="lefttop", rb=None):
        return [chk(ref, pre, "repeat", "repeat_on", x, y, "playlist.isLoop", "playlist.setLoop(true)",
                    "playlist.setLoop(false);playlist.setRepeat(true)", "Repeat: off", "Repeat: all",
                    lt, rb, visible="not playlist.isRepeat"),
                btn(ref, pre, "repeat1_on", x, y, "playlist.setRepeat(false)", "Repeat: one", lt, rb,
                    visible="playlist.isRepeat")]

    # ------------------------------------------------ window body composer
    def compose_body(W, H, top_h, bot_h, well_box, panel_box, glows=False, logo=False, r=0):
        """returns opaque reference image of the whole window (binary alpha outline)"""
        top = grad(W, top_h, MID, MID, horiz=False)
        mid = Image.new("RGBA", (W, H-top_h-bot_h), MID + (255,))
        bot = grad(W, bot_h, MID, MID, horiz=False)
        ref = Image.new("RGBA", (W, H)); ref.paste(top, (0, 0)); ref.paste(mid, (0, top_h)); ref.paste(bot, (0, H-bot_h))
        if glows:
            ga = 90 if dark else 45
            gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
            gd.ellipse((-90, H-150, 260, H+150), fill=t["a1"] + (ga,))
            gd.ellipse((W-260, H-150, W+90, H+150), fill=t["a2"] + (int(ga*.85),))
            gl = gl.filter(ImageFilter.GaussianBlur(45))
            # keep glows inside the fixed corner pieces (300 px) and the bottom band
            fm = Image.new("L", (W, H), 0)
            fm.paste(fade_x(300, bot_h, "left", 110), (0, H-bot_h))
            fm.paste(fade_x(300, bot_h, "right", 110), (W-300, H-bot_h))
            vf = Image.new("L", (1, H), 0); vp = vf.load()
            for y in range(H):
                d = y - (H - bot_h)
                vp[0, y] = 0 if d <= 0 else (255 if d >= 50 else int(255 * (d / 50) ** 2))
            fm = ImageChops.multiply(fm, vf.resize((W, H)))
            gl.putalpha(ImageChops.multiply(gl.getchannel("A"), fm))
            ref.alpha_composite(gl)
        if panel_box:
            x, y, w, h = panel_box
            ref.alpha_composite(sk.glass_panel(w, h, 16, 14 if dark else 10, 26 if dark else 30), (x, y))
        if well_box:
            x, y, w, h = well_box[:4]
            ref.alpha_composite(sk.glass_panel(w, h, 14, 255, 34 if dark else 40,
                                               base=(0, 0, 0) if well_box[4:] == () else well_box[4]), (x, y))
        ov = Image.new("RGBA", (W*S, H*S), (0, 0, 0, 0))
        ImageDraw.Draw(ov).rounded_rectangle((S//2, S//2, W*S-S//2-1, H*S-S//2-1), r*S,
                                             outline=t["glass"] + (40 if dark else 34,), width=S)
        ref.alpha_composite(down(ov, W, H))
        if logo:
            d = ImageDraw.Draw(ref)
            d.text((18, top_h//2), "VLC", font=ImageFont.truetype(FONT_B, 14), fill=t["fg"], anchor="lm")
        ref.putalpha(rrmask(W, H, r))
        return binarize(ref)

    def slice_body(pre, ref, top_h, bot_h, tl_w, tr_w, bl_w, br_w, c, action="move"):
        """cut ref into: top band (L, M-col, R), middle 9-slice (corner c), bottom band (L, M-col, R).
        Returns (elements, rebuilt reference)."""
        W, H = ref.size; mx = W // 2
        els = []; rebuilt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        def put(im, bid, x, y, lt, rb, scale=False, w=None, h=None):
            sk.emit(im, bid)
            kw = dict(resize="scale") if scale else {}
            if w: kw["width"] = w
            if h: kw["height"] = h
            els.append(img(bid, x, y, lt, rb, action=action, **kw))
            tw, th = w or im.width, h or im.height
            for yy in range(0, th, im.height):
                for xx in range(0, tw, im.width):
                    rebuilt.paste(im.crop((0, 0, min(im.width, tw-xx), min(im.height, th-yy))), (x+xx, y+yy))
        T = 32  # tile size; pieces are uniform along the stretched axis, so they tile seamlessly (no scaling)
        # top band
        put(ref.crop((0, 0, tl_w, top_h)), f"{pre}t_l", 0, 0, "lefttop", "lefttop")
        put(ref.crop((mx, 0, mx+T, top_h)), f"{pre}t_m", tl_w, 0, "lefttop", "righttop", False, W-tl_w-tr_w, top_h)
        put(ref.crop((W-tr_w, 0, W, top_h)), f"{pre}t_r", W-tr_w, 0, "righttop", "righttop")
        # middle 9-slice
        y0, y1 = top_h, H-bot_h; my = (y0+y1)//2
        put(ref.crop((0, y0, c, y0+c)), f"{pre}m_tl", 0, y0, "lefttop", "lefttop")
        put(ref.crop((mx, y0, mx+T, y0+c)), f"{pre}m_t", c, y0, "lefttop", "righttop", False, W-2*c, c)
        put(ref.crop((W-c, y0, W, y0+c)), f"{pre}m_tr", W-c, y0, "righttop", "righttop")
        put(ref.crop((0, my, c, my+T)), f"{pre}m_l", 0, y0+c, "lefttop", "leftbottom", False, c, y1-y0-2*c)
        put(ref.crop((mx, my, mx+T, my+T)), f"{pre}m_c", c, y0+c, "lefttop", "rightbottom", False, W-2*c, y1-y0-2*c)
        put(ref.crop((W-c, my, W, my+T)), f"{pre}m_r", W-c, y0+c, "righttop", "rightbottom", False, c, y1-y0-2*c)
        put(ref.crop((0, y1-c, c, y1)), f"{pre}m_bl", 0, y1-c, "leftbottom", "leftbottom")
        put(ref.crop((mx, y1-c, mx+T, y1)), f"{pre}m_b", c, y1-c, "leftbottom", "rightbottom", False, W-2*c, c)
        put(ref.crop((W-c, y1-c, W, y1)), f"{pre}m_br", W-c, y1-c, "rightbottom", "rightbottom")
        # bottom band
        put(ref.crop((0, H-bot_h, bl_w, H)), f"{pre}b_l", 0, H-bot_h, "leftbottom", "leftbottom")
        put(ref.crop((mx, H-bot_h, mx+T, H)), f"{pre}b_m", bl_w, H-bot_h, "leftbottom", "rightbottom", False,
            W-bl_w-br_w, bot_h)
        put(ref.crop((W-br_w, H-bot_h, W, H)), f"{pre}b_r", W-br_w, H-bot_h, "rightbottom", "rightbottom")
        return els, rebuilt

    def resizers(pre, ref, W, H, top_h, bot_h, c, bl_w, br_w):
        my = (top_h + H - bot_h)//2
        sk.emit(ref.crop((W-6, my, W, my+32)), f"{pre}edge_v")
        sk.emit(ref.crop((W//2, H-6, W//2+32, H)), f"{pre}edge_h")
        grip = Image.new("RGBA", (14, 14), (0, 0, 0, 0)); gd = ImageDraw.Draw(grip)
        for (x, y) in [(10, 2), (6, 6), (10, 6), (2, 10), (6, 10), (10, 10)]:
            gd.ellipse((x, y, x+2, y+2), fill=t["dim"] + (200,))
        sk.raw["grip"] = grip
        gid = sk.emit(flat_on(grip, ref.crop((W-20, H-20, W-6, H-6))), f"{pre}grip")
        return [img(f"{pre}edge_v", W-6, top_h+c, "righttop", "rightbottom", width=6, height=H-top_h-bot_h-2*c,
                    action="resizeE"),
                img(f"{pre}edge_h", bl_w, H-6, "leftbottom", "rightbottom", width=W-bl_w-br_w, height=6,
                    action="resizeS"),
                img(gid, W-20, H-20, "rightbottom", "rightbottom", action="resizeSE")]

    windows = []
    LB, RB = "leftbottom", "rightbottom"

    # ================================================================ MAIN FULL LAYOUT
    W, H = 860, 600
    TOP, BOT = 44, 132
    VX, VY = 14, TOP+2
    VW, VH = W-28, H-BOT-2-VY
    PY, PHh = H-124, 112
    ref0 = compose_body(W, H, TOP, BOT, (VX-2, VY-2, VW+4, VH+4), (14, PY, W-28, PHh), logo=True)
    els, ref = slice_body("mn_", ref0, TOP, BOT, 200, 200, 300, 300, 30)
    ty = (TOP-TB)//2
    els.append(text(62, TOP//2-8, W-62-160, "$N", fg, font="fb", lt="lefttop", rb="righttop", scrolling="auto"))
    els += [chk(ref, "mn_", "tpin", "tpin_on", W-144, ty, "vlc.isOnTop", "vlc.onTop()", "vlc.onTop()",
                "Always on top", "Always on top: on", "righttop"),
            btn(ref, "mn_", "tmin", W-112, ty, "vlc.minimize()", "Minimize", "righttop"),
            chk(ref, "mn_", "tmax", "trestore", W-80, ty, "main_window.isMaximized", "main_window.maximize()",
                "main_window.unmaximize()", "Maximize", "Restore", "righttop"),
            btn(ref, "mn_", "tclose", W-48, ty, "vlc.quit()", "Close", "righttop")]
    els.append(img("noart", VX, VY, "lefttop", "rightbottom", width=VW, height=VH, resize="scale2", art="true",
                   visible="not vlc.hasVout"))
    els.append(E("Video", x=VX, y=VY, width=VW, height=VH, autoresize="false", lefttop="lefttop", rightbottom="rightbottom"))
    SW = W-200
    els += [text(16, PY+10, 78, "$T", fg, align="right", lt=LB),
            slider(ref, "mn_seek_", 100, PY+9, SW, "time", "$T / $D", LB, RB),
            text(W-94, PY+10, 80, "-$L", dim, lt=RB)]
    CY = H-56
    yb = CY-B//2
    els += [btn(ref, "mn_", "open", 26, yb, "dialogs.file()", "Open media", LB),
            btn(ref, "mn_", "stop", 64, yb, "vlc.stop()", "Stop", LB),
            chk(ref, "mn_", "shuffle", "shuffle_on", 108, yb, "playlist.isRandom", "playlist.setRandom(true)",
                "playlist.setRandom(false)", "Shuffle: off", "Shuffle: on", LB)]
    els += repeat_ctl(ref, "mn_", 146, yb, LB)
    els += [btn(ref, "mn_", "slower", 194, CY-SB//2, "vlc.slower()", "Slower", LB),
            text(224, CY-7, 48, "$Rx", dim, align="center", lt=LB),
            btn(ref, "mn_", "faster", 272, CY-SB//2, "vlc.faster()", "Faster", LB)]
    cpw = NB+8+BIG+8+NB
    px0, py0 = (W-cpw)//2, CY-BIG//2
    els.append(E("Panel", [
        btn(ref, "mn_", "prev", 0, (BIG-NB)//2, "playlist.previous()", "Previous", ox=px0, oy=py0),
        chk(ref, "mn_", "bplay", "bpause", NB+8, 0, "vlc.isPlaying", "vlc.play()", "vlc.pause()", "Play", "Pause", ox=px0, oy=py0),
        btn(ref, "mn_", "next", NB+8+BIG+8, (BIG-NB)//2, "playlist.next()", "Next", ox=px0, oy=py0),
    ], x=px0, y=py0, width=cpw, height=BIG, lefttop=LB, rightbottom=LB, xkeepratio="true"))
    VOLW = 100
    els += [chk(ref, "mn_", "vol", "mute", W-286, yb, "vlc.isMute", "vlc.mute()", "vlc.mute()", "Mute", "Unmute", RB),
            slider(ref, "mn_vol_", W-250, CY-8, VOLW, "volume", "Volume $V%", RB),
            chk(ref, "mn_", "list", "list_on", W-140, yb, "playlist_window.isVisible", "playlist_window.show()",
                "playlist_window.hide()", "Show playlist", "Hide playlist", RB),
            btn(ref, "mn_", "mini", W-100, yb, "main_window.setLayout(mini_layout)", "Mini player", RB),
            btn(ref, "mn_", "full", W-60, yb, "vlc.fullscreen()", "Full screen", RB)]
    els += resizers("mn_", ref, W, H, TOP, BOT, 30, 300, 300)
    full_layout = E("Layout", [E("Group", els, x=0, y=0)], id="full_layout", width=W, height=H,
                    minwidth=780, minheight=440, maxwidth=7680, maxheight=4320)

    # ================================================================ MINI LAYOUT
    MW, MH = 528, 88
    mref = Image.new("RGBA", (MW, MH), MID + (255,))
    mref.alpha_composite(sk.glass_panel(60, 60, 12, 255, 34, base=(0, 0, 0)), (14, 14))
    ov = Image.new("RGBA", (MW*S, MH*S), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rectangle((S//2, S//2, MW*S-S//2-1, MH*S-S//2-1), outline=t["glass"] + (40 if dark else 34,), width=S)
    mref.alpha_composite(down(ov, MW, MH)); mref = binarize(mref)
    sk.emit(mref, "mini_bg")
    mels = [img("mini_bg", 0, 0, action="move"),
            img("noart", 16, 16, width=56, height=56, resize="scale2", art="true", action="move"),
            text(88, 15, 246, "$N", fg, font="fb", scrolling="auto"),
            text(88, 35, 246, "$T  /  $D", dim),
            slider(mref, "mi_seek_", 84, 56, 252, "time", "$T / $D"),
            btn(mref, "mi_", "prev", 346, (MH-NB)//2, "playlist.previous()", "Previous"),
            chk(mref, "mi_", "mplay", "mpause", 388, (MH-MB)//2, "vlc.isPlaying", "vlc.play()", "vlc.pause()", "Play", "Pause"),
            btn(mref, "mi_", "next", 388+MB+4, (MH-NB)//2, "playlist.next()", "Next"),
            btn(mref, "mi_", "texpand", MW-40, 10, "main_window.setLayout(full_layout)", "Back to full player"),
            btn(mref, "mi_", "tclose", MW-40, MH-38, "vlc.quit()", "Close")]
    mini_layout = E("Layout", [E("Group", mels, x=0, y=0)], id="mini_layout", width=MW, height=MH)
    windows.append(E("Window", [full_layout, mini_layout], id="main_window", x=120, y=80, visible="true",
                     dragdrop="true", playondrop="true"))

    # ================================================================ PLAYLIST WINDOW
    PW, PH = 380, 540
    PTOP, PBOT = 46, 64
    LX, LY = 14, PTOP+2
    LW, LH = PW-28, PH-PBOT-LY
    pref0 = compose_body(PW, PH, PTOP, PBOT, (LX, LY, LW, LH, t["well"]), None, glows=False)
    pels, pref = slice_body("pl_", pref0, PTOP, PBOT, 150, 80, 230, 120, 30)
    pels += [text(18, PTOP//2-8, 200, "Playlist", fg, font="fb"),
             btn(pref, "pl_", "tclose", PW-44, (PTOP-TB)//2, "playlist_window.hide()", "Close", "righttop")]
    TRX, TRY, TRH = PW-30, LY+12, LH-24
    wellc = pref.getpixel((PW//2, PH//2))[:3]
    trk = Image.new("RGBA", (4, 32), lerp(wellc, t["glass"], .14 if dark else .12) + (255,)); sk.emit(trk, "pl_sbtrack")
    sbk = Image.new("RGBA", (12*S, 34*S), (0, 0, 0, 0))
    ImageDraw.Draw(sbk).rounded_rectangle((3*S, 0, 9*S-1, 34*S-1), 3*S, fill=lerp(t["a1"], t["a2"], .5) + (255,))
    sbk = flat_on(down(sbk, 12, 34), Image.new("RGBA", (12, 34), wellc + (255,)), thr=100)
    sk.emit(sbk, "pl_sbknob")
    pels.append(img("pl_sbtrack", TRX, TRY, "righttop", "rightbottom", width=4, height=TRH))
    sel = lerp(t["well"], t["a1"], .35)
    pels.append(E("Playtree",
                  [E("Slider", id="pl_slider", x=TRX-4, y=TRY, up="pl_sbknob", down="pl_sbknob", over="pl_sbknob",
                     points=f"(6,{TRH-17}),(6,17)", thickness=12, lefttop="righttop", rightbottom="rightbottom")],
                  id="playtree", x=LX+10, y=LY+10, width=LW-20-26, height=LH-20, font="f", flat="true",
                  fgcolor=dim, playcolor=hexc(t["a2"] if dark else t["a1"]), selcolor=hexc(sel),
                  bgcolor1=hexc(wellc), bgcolor2=hexc(wellc), lefttop="lefttop", rightbottom="rightbottom"))
    BY = PH-PBOT//2-SB//2
    pels += [btn(pref, "pl_", "pplus", 16, BY, "playlist.add()", "Add files", LB),
             btn(pref, "pl_", "pminus", 50, BY, "playlist.del()", "Remove selected", LB),
             btn(pref, "pl_", "psort", 84, BY, "playlist.sort()", "Sort", LB),
             chk(pref, "pl_", "shuffle", "shuffle_on", 126, PH-PBOT//2-B//2, "playlist.isRandom", "playlist.setRandom(true)",
                 "playlist.setRandom(false)", "Shuffle: off", "Shuffle: on", LB)]
    pels += repeat_ctl(pref, "pl_", 164, PH-PBOT//2-B//2, LB)
    pels += [btn(pref, "pl_", "pload", PW-90, BY, "playlist.load()", "Load playlist", RB),
             btn(pref, "pl_", "psave", PW-56, BY, "playlist.save()", "Save playlist", RB)]
    pels += resizers("pl_", pref, PW, PH, PTOP, PBOT, 30, 230, 120)
    pl_layout = E("Layout", [E("Group", pels, x=0, y=0)], id="pl_layout", width=PW, height=PH,
                  minwidth=320, minheight=300, maxwidth=2000, maxheight=3000)
    windows.append(E("Window", [pl_layout], id="playlist_window", x=1000, y=80, visible="false",
                     dragdrop="true", playondrop="false"))

    # ================================================================ FULLSCREEN CONTROLLER
    FW, FH = 760, 124
    fref = Image.new("RGBA", (FW, FH), MID + (255,))
    ov = Image.new("RGBA", (FW*S, FH*S), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rectangle((S//2, S//2, FW*S-S//2-1, FH*S-S//2-1), outline=t["glass"] + (44 if dark else 34,), width=S)
    fref.alpha_composite(down(ov, FW, FH)); fref = binarize(fref)
    sk.emit(fref, "fsc_bg")
    FCY = 82
    cx = (FW-cpw)//2
    fyb = FCY-B//2
    fels = [img("fsc_bg", 0, 0, action="move"),
            text(12, 15, 78, "$T", fg, align="right"),
            slider(fref, "fs_seek_", 96, 14, FW-192, "time", "$T / $D"),
            text(FW-90, 15, 80, "-$L", dim),
            chk(fref, "fs_", "vol", "mute", 22, fyb, "vlc.isMute", "vlc.mute()", "vlc.mute()", "Mute", "Unmute"),
            slider(fref, "fs_vol_", 60, FCY-8, VOLW, "volume", "Volume $V%"),
            btn(fref, "fs_", "stop", 176, fyb, "vlc.stop()", "Stop"),
            btn(fref, "fs_", "prev", cx, FCY-NB//2, "playlist.previous()", "Previous"),
            chk(fref, "fs_", "bplay", "bpause", cx+NB+8, FCY-BIG//2, "vlc.isPlaying", "vlc.play()", "vlc.pause()", "Play", "Pause"),
            btn(fref, "fs_", "next", cx+NB+8+BIG+8, FCY-NB//2, "playlist.next()", "Next"),
            btn(fref, "fs_", "slower", FW-220, FCY-SB//2, "vlc.slower()", "Slower"),
            text(FW-190, FCY-7, 48, "$Rx", dim, align="center"),
            btn(fref, "fs_", "faster", FW-142, FCY-SB//2, "vlc.faster()", "Faster"),
            btn(fref, "fs_", "unfull", FW-60, fyb, "vlc.fullscreen()", "Exit full screen")]
    fsc_layout = E("Layout", [E("Group", fels, x=0, y=0)], id="fsc_layout", width=FW, height=FH)
    windows.append(E("Window", [fsc_layout], id="fullscreenController", x=0, y=0, visible="false", dragdrop="false"))

    # ================================================================ write
    shutil.copy(FONT_R, sk.out); shutil.copy(FONT_B, sk.out)
    head = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE Theme PUBLIC "-//VideoLAN//DTD VLC Skins V2.0//EN" "skin.dtd">\n'
            '<Theme version="2.0" magnet="15" alpha="255" movealpha="255">\n'
            f'  <ThemeInfo name="VLC {name}" author="Claude" email="" webpage=""/>\n')
    bm = "".join(f'  <Bitmap id="{b}" file="{b}.png" alphacolor="#FF00FF"/>\n' for b in sk.bitmaps)
    fonts = '  <Font id="f" file="DejaVuSans.ttf" size="11"/>\n  <Font id="fb" file="DejaVuSans-Bold.ttf" size="12"/>\n'
    xml = head + bm + fonts + "".join(xml_el(w, 1) for w in windows) + "</Theme>\n"
    open(os.path.join(sk.out, "theme.xml"), "w").write(xml)
    vlt = f"{OUT_ROOT}/VLC-2026-{name}.vlt"
    with tarfile.open(vlt, "w:gz") as tf:
        for f in sorted(os.listdir(sk.out)): tf.add(os.path.join(sk.out, f), arcname=f)
    pickle.dump(windows, open(f"{OUT_ROOT}/{name}/windows.pkl", "wb"))
    return sk


if __name__ == "__main__":
    for n in (sys.argv[1:] or list(THEMES)):
        sk = build(n); print(n, len(sk.bitmaps), "bitmaps")
