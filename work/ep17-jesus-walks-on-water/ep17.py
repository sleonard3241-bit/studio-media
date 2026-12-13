"""Episode 17: Jesus Walks on Water (Matthew 14:22-34). Built on engine.py + kit.py + storm_art (Sea of Galilee, the boat).
Voices: Narrator (George), Pip (Alice), Jesus (Bill), Peter (Will), Disciple (Chris).
PIP FLIES or perches far from everyone (never in a bubble or window, never noticed by anyone).
Nothing frightening: the storm is wind, rain and waves; Peter only sinks to his waist and Jesus catches him at once."""
import math, random, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engine as E
from engine import (Person, Bird, Scene, path, seg, ease, lerp, within, T, D, pop, paste_c, WW, WH, FPS)
import chars2, bgs2
import kit
from kit import Sprite, TiltScene, W2S, rain, lightning, hearts, splash
import storm_art as S
from storm_art import Boat, Layer

VERT = False   # set by the Short builder


def En(n): return E.E(n)


def sticker(text, size=76, **kw):
    if VERT: size = min(size, int(880 / (0.6 * max(1, len(text)))))
    return E.sticker(text, size, **kw)


E.SCENE_LINES = {1: (1, 2), 2: (3, 4), 3: (5, 7), 4: (8, 9), 5: (10, 11), 6: (12, 13), 7: (14, 18), 8: (19, 23), 9: (24, 28),
                 10: (29, 33), 11: (34, 34), 12: (35, 39)}
_bg = {}


def bg(name, fn):
    if name not in _bg: _bg[name] = fn()
    return _bg[name]


def SY(): return 400 if VERT else 190
def SXL(): return E.OW / 2 if VERT else E.OW * 0.30
def SXR(): return E.OW / 2 if VERT else E.OW * 0.70
def SXC(): return E.OW / 2


def n_in(ta, n): return within(ta, T(n), En(n))


# ---------- the storm clock (one for the whole episode) ----------
T_CEASE = None


def storm(ta):
    if ta < T(3): return 1.0                       # cold open: the storm at night
    if ta < T(10): return 0.0
    tc = T(29) + D(29) * 0.55
    if ta < tc: return seg(ta, T(10), T(10) + 3.0)
    return 1 - seg(ta, tc, tc + 1.8)


def sail_st(ta):
    x = max(0.0, min(1.0, (storm(ta) - 0.1) / 0.6)); return x * x * (3 - 2 * x)


# ---------- Pip in flight ----------
def flight(keys, size=130, perch_after=None, gust=0.0):
    def f(ta):
        x, y = path(ta, keys)
        x2, _ = path(ta + 0.08, keys)
        n = E.cur_line(ta)
        s = dict(x=x, size=size, z=9999, mood="joy" if n is not None and E.L[n]["speaker"] == "Pip" else "happy")
        if perch_after is not None and ta >= perch_after:
            s.update(y=y, fly=False, flip=False); return s
        g = gust * storm(ta)
        s.update(x=x + math.sin(ta * 1.7) * 30 * g, y=y + math.sin(ta * 3.1) * 16 + math.sin(ta * 5.3) * 14 * g, fly=True, flip=(x2 < x - 0.5))
        return s
    return f


def hover(x, y, size=130, gust=1.0, mood_fn=None):
    """Pip hovering in the sky far above the action (flapping into the wind)"""
    def f(ta):
        g = gust * storm(ta)
        n = E.cur_line(ta)
        mood = "joy" if n is not None and E.L[n]["speaker"] == "Pip" else "happy"
        if mood_fn: mood = mood_fn(ta) or mood
        return dict(x=x + math.sin(ta * 0.9) * 40 + math.sin(ta * 1.7) * 25 * g, y=y + math.sin(ta * 3.1) * 16 + math.sin(ta * 5.3) * 12 * g,
                    size=size, z=9999, fly=True, flip=math.cos(ta * 0.9) < 0, mood=mood)
    return f


# ---------- sprites ----------
def portrait(name, h=520, arms="down", mood="happy", mouth="closed"):
    im = chars2.compose(name, h, arms, mood, "open", mouth, 0)
    bb = im.getbbox()
    return im.crop(bb) if bb else im


def card(im, w=420, h=320, bgc=(255, 250, 236), label=None):
    c = Image.new("RGBA", (w + 24, h + 24 + (70 if label else 0)), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    sh = Image.new("RGBA", c.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([14, 18, w + 14, h + 18], radius=36, fill=(0, 0, 0, 90))
    c.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    d.rounded_rectangle([4, 4, w + 4, h + 4], radius=36, fill=bgc + (255,), outline=(120, 80, 70, 255), width=6)
    sc = min((w - 50) / im.width, (h - 40) / im.height); im2 = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
    c.alpha_composite(im2, (4 + (w - im2.width) // 2, 4 + (h - im2.height) // 2 + 6))
    if label:
        st = sticker(label, 54, fg=(60, 100, 170)); c.alpha_composite(st, ((c.width - st.width) // 2, h - 10))
    return c


class WaterP(Person):
    """a person standing ON the water: everything below the wavy surface line s['surf'] is hidden, with a little foam ring"""
    def draw(self, fr, ta, s, cam, spk_x):
        if s is None or s.get("alpha", 1) <= 0.01: return
        surf = s.get("surf")
        if surf is None: return super().draw(fr, ta, s, cam, spk_x)
        tmp = fr.copy(); super().draw(tmp, ta, s, cam, spk_x)
        k = cam[2]; amp = 6 + 10 * storm(ta)
        xs = np.linspace(s["x"] - self.h * 0.6, s["x"] + self.h * 0.6, 24)
        pts = [W2S(cam, x, surf + amp * math.sin(x * 0.03 + ta * 3.0)) for x in xs]
        poly = [(pts[0][0], -10)] + pts + [(pts[-1][0], -10)]
        m = Image.new("L", fr.size, 0); ImageDraw.Draw(m).polygon(poly, fill=255)
        fr.paste(tmp, (0, 0), m)
        d = ImageDraw.Draw(fr, "RGBA")
        sx, sy = W2S(cam, s["x"], surf + 4)
        rw = self.h * 0.26 * k * (1 + 0.08 * math.sin(ta * 4))
        d.ellipse([sx - rw, sy - rw * 0.16, sx + rw, sy + rw * 0.16], outline=(235, 245, 255, 200), width=max(2, int(5 * k)))
        rw2 = rw * (1.3 + 0.3 * ((ta * 0.8) % 1))
        d.ellipse([sx - rw2, sy - rw2 * 0.15, sx + rw2, sy + rw2 * 0.15], outline=(235, 245, 255, int(140 * (1 - (ta * 0.8) % 1))), width=max(1, int(3 * k)))


def water_fx(fr, ta, s_, seed=5, light=None):
    if s_ > 0.03: rain(fr, ta, s_, seed=seed)
    if light: lightning(fr, ta, light)


# ================= the middle of the sea (boat + Jesus + Peter on the water) =================
ML = 1400; MSC = ML / 2540
MX, MGY = 880, 1120
SURF = 1262          # water surface where people stand
PH = 430             # height of a standing person at this distance
CREW = {"James": (700, -420, 11), "John": (680, -170, 12), "Andrew": (720, 90, 13), "Peter": (740, 330, 14)}
J_X = 2180


def mpos(ta):
    s_ = storm(ta)
    return MX + math.sin(ta * 0.7) * 18, MGY + math.sin(ta * 1.3) * 6 + s_ * (math.sin(ta * 2.1) * 20 + math.sin(ta * 3.4) * 8)


def ev(cold):
    """event times for the scenes on the water"""
    if cold:
        return dict(out=T(2) + 0.2, walk1=En(2) + 1.5, sink=1e9, catch=1e9, back=1e9, jesus_in=-99)
    return dict(out=T(22) + 0.2, walk1=T(22) + D(22) * 0.95, sink=T(24) + D(24) * 0.55, catch=T(26) + D(26) * 0.45, back=T(29) - 0.3, jesus_in=T(14) - 99)


def build_mid(k, cold=False):
    e = ev(cold)
    b = bg("lake_storm", lambda: S.galilee("storm"))
    b2 = mix = None
    if k == 10:
        b2 = bg("lake_night", lambda: S.galilee("night")); mix = lambda ta: seg(ta, T(29) + D(29) * 0.5, T(30) + 1.5)
    water = lambda ta: (0.70 - 0.06 * storm(ta) + 0.05 * storm(ta) * math.sin(ta * 2.0), 4 + 18 * storm(ta), 0.5 + 1.5 * storm(ta))
    boat = Boat(ML, mpos, lambda ta: (1.0 if k != 10 or ta < T(30) else 1.0, sail_st(ta)), z0=1000, dark=0.85, water=water)
    peter_x0 = MX + CREW["Peter"][1] * MSC * 1.0
    BOW_R = MX + ML * 0.46        # right end of the boat (stern) where Peter climbs out

    # where Peter stands on the water
    def peter_water(ta):
        if ta < e["out"]: return None
        # climb over the stern and step down onto the water
        if ta < e["out"] + 1.4:
            p = (ta - e["out"]) / 1.4
            cx, gy = mpos(ta)
            x = lerp(cx + CREW["Peter"][1] * MSC, BOW_R + 120, ease(p))
            y = lerp(gy + 0.24 * PH, SURF, ease(p)) - math.sin(p * math.pi) * 120
            return dict(x=x, y=y, surf=SURF if p > 0.7 else None, look=1, mood="surprised", arms="out", walk=False)
        x_meet = J_X - 260
        if ta < e["sink"]:
            x, _ = path(ta, [(e["out"] + 1.4, BOW_R + 120, 0), (e["walk1"], x_meet, 0)])
            s = dict(x=x, y=SURF + 4, surf=SURF, look=1, mood="joy", arms="out", walk=ta < e["walk1"])
            if not cold and within(ta, T(24), e["sink"]): s.update(mood="worried", look=-1 if int(ta * 2) % 2 else 1, arms="out")
            return s
        if ta < e["catch"] + 0.4:   # sinking slowly (only to the waist)
            sk = seg(ta, e["sink"], e["sink"] + 2.2) * PH * 0.42
            s = dict(x=x_meet + math.sin(ta * 6) * 4, y=SURF + 4 + sk, surf=SURF, look=1, mood="worried", arms="up")
            if n_in(ta, 25): s.update(mood="worried", arms="up")
            return s
        # lifted up by Jesus' hand
        up = seg(ta, e["catch"] + 0.4, e["catch"] + 1.6)
        s = dict(x=x_meet + 60 * up, y=SURF + 4 + PH * 0.42 * (1 - up), surf=SURF, look=1, mood="sad" if n_in(ta, 27) else "surprised", arms="reach")
        if ta > En(27) + 0.3: s.update(mood="happy", arms="down")
        if ta > e["back"]:
            x, _ = path(ta, [(e["back"], x_meet + 60, 0), (e["back"] + 3.0, BOW_R + 140, 0)])
            s.update(x=x, walk=ta < e["back"] + 3.0, look=-1, mood="happy", arms="down")
            if ta > e["back"] + 3.0:
                p = seg(ta, e["back"] + 3.0, e["back"] + 4.2)
                cx, gy = mpos(ta)
                s.update(x=lerp(BOW_R + 140, cx + CREW["Peter"][1] * MSC, p), y=lerp(SURF + 4, gy + 0.24 * PH, p) - math.sin(p * math.pi) * 110,
                         surf=SURF if p < 0.3 else None)
                if p >= 1: return None
        return s

    def peter_in_boat(ta):
        return ta < e["out"] or ta > e["back"] + 4.2

    def jesus_water(ta):
        if not cold and k == 10 and ta > e["back"] + 4.4: return None
        x = J_X
        s = dict(x=x, y=SURF + 4, surf=SURF, look=-1, mood="happy", arms="down", glow=0.22)
        if cold:
            x, _ = path(ta, [(-1, J_X + 250, 0), (En(2), J_X, 0)]); s.update(x=x, walk=True)
            if ta > T(2) + 0.5: s.update(arms="out")
            return s
        if n_in(ta, 17): s.update(arms="out", glow=0.4)
        if n_in(ta, 21): s.update(arms="wave", glow=0.35)
        if within(ta, e["sink"] + 0.6, e["catch"] + 1.8):
            x, _ = path(ta, [(e["sink"] + 0.6, J_X, 0), (e["catch"], J_X - 150, 0)])
            s.update(x=x, arms="reach", walk=ta < e["catch"], mood="neutral" if ta < e["catch"] else "happy")
        if within(ta, e["catch"] + 1.8, 1e9): s.update(x=J_X - 150)
        if n_in(ta, 27): s.update(arms="out", mood="happy")
        if ta > e["back"]:
            x, _ = path(ta, [(e["back"] + 0.4, J_X - 150, 0), (e["back"] + 3.4, BOW_R + 260, 0)])
            s.update(x=x, walk=ta < e["back"] + 3.4, arms="down")
            if ta > e["back"] + 3.4:
                p = seg(ta, e["back"] + 3.4, e["back"] + 4.4)
                cx, gy = mpos(ta)
                s.update(x=lerp(BOW_R + 260, cx + 520, p), y=lerp(SURF + 4, gy + 0.24 * PH, p) - math.sin(p * math.pi) * 110, surf=SURF if p < 0.3 else None)
        return s

    def disciple(name, ta):
        h, rx, seed = CREW[name]
        s = dict(rx=rx * MSC, mood="worried" if storm(ta) > 0.4 else "happy", arms="down", look=1)
        if cold:
            s.update(mood="surprised", arms="out" if name == "John" else "down"); return s
        if within(ta, T(14), En(15)): s.update(mood="surprised", arms="out" if name in ("John", "Andrew") else "point_r")
        if within(ta, T(16), En(18)): s.update(mood="surprised" if ta < En(17) else "joy")
        if within(ta, T(19), e["sink"]): s.update(mood="surprised", arms="out" if ta > e["out"] else "down")
        if within(ta, e["sink"], e["catch"] + 1.0): s.update(mood="worried", arms="reach")
        if within(ta, e["catch"] + 1.0, T(29)): s.update(mood="happy", arms="down")
        if ta > T(29) + D(29) * 0.6: s.update(mood="surprised" if ta < T(30) + 1.5 else "joy", look=1)
        if within(ta, T(31), 1e9):
            ph = (ta - T(31) + rx * 0.001) % 2.4
            s.update(mood="joy", arms="together" if ph < 1.6 else "up", dy=22 * seg(ta, T(31), T(31) + 0.8))
        if name == "James" and n_in(ta, 15): s.update(arms="point_r", mood="surprised")
        if name == "James" and n_in(ta, 32): s.update(arms="out", dy=0)
        return s

    for name, (h, rx, seed) in CREW.items():
        if name == "Peter":
            def fp(ta, rx=rx):
                if not peter_in_boat(ta): return None
                s = dict(rx=rx * MSC, look=1, mood="happy" if not cold else "surprised", arms="down")
                if not cold and storm(ta) > 0.4: s["mood"] = "worried"
                if not cold and within(ta, T(19), En(20)): s.update(mood="happy", arms="out")
                if not cold and ta > e["back"]:
                    s.update(mood="joy")
                    if within(ta, T(31), 1e9):
                        ph = (ta - T(31)) % 2.4; s.update(arms="together" if ph < 1.6 else "up", dy=22 * seg(ta, T(31), T(31) + 0.8))
                return s
            boat.add("Peter", h * MSC, fp, seed=seed)
        else:
            boat.add(name, h * MSC, (lambda ta, n=name: disciple(n, ta)), speaker="Disciple" if name == "James" else None, seed=seed)
    if k == 10:
        def jin(ta):
            if ta <= e["back"] + 4.4: return None
            return dict(rx=520, look=-1, mood="happy", arms="out" if within(ta, T(31), En(32)) else "down", glow=0.25)
        boat.add("Jesus", 720 * MSC, jin, speaker="Jesus_in", seed=6)
    acts = boat.finish()
    acts.append(WaterP("Peter", PH * 0.97, lambda ta: (lambda s: None if s is None else dict(s, z=1200))(peter_water(ta)), speaker="Peter", seed=14))
    jw = WaterP("Jesus", PH, lambda ta: (lambda s: None if s is None else dict(s, z=1190))(jesus_water(ta)), speaker="Jesus", seed=6)
    acts.append(jw)
    pw = [a for a in acts if isinstance(a, WaterP) and a.name == "Peter"][0]

    # Pip hovering high in the sky (left), far from everyone
    pip_fn = hover(420, 360, 120, 1.0)
    if cold:
        pip_fn = flight([(-5, -200, 250), (T(2), 300, 300), (En(2) + 2, 420, 260)], 120, gust=1.0)
    acts.append(Bird(120, pip_fn))

    stk = {}
    def S_(key, *a, **kw):
        if key not in stk: stk[key] = sticker(*a, **kw)
        return stk[key]

    def fx(fr, ta, cam):
        s_ = storm(ta)
        water_fx(fr, ta, s_, seed=7)
        cx, gy = mpos(ta)
        if cold:
            pop(fr, S_("wow", "Walking on water!", 90, fg=(60, 100, 170)), SXR(), SY(), ta, T(1) + D(1) * 0.7, En(1) + 0.3, 0.2)
            pop(fr, S_("pet", "Peter too!", 100, fg=(220, 110, 30)), SXR(), SY(), ta, T(2) + D(2) * 0.6, En(2) + 0.6, 0.2)
            return
        if k == 7:
            pop(fr, S_("spirit", "\"It is a spirit!\"", 90, fg=(60, 100, 170)), SXL(), SY(), ta, T(15) - 0.1, En(15) + 0.8, 0.2)
            pop(fr, S_("itisi", "\"It is I!\"", 100, fg=(220, 110, 30)), SXL(), SY(), ta, T(17) + D(17) * 0.35, En(17) + 0.4, 0.2)
            pop(fr, S_("cheer", "Cheer up!", 100, fg=(70, 130, 60)), SXR(), SY(), ta, T(18) + 0.1, T(18) + D(18) * 0.4, 0.2)
            pop(fr, S_("jesus", "It was Jesus!", 96, fg=(220, 110, 30)), SXR(), SY(), ta, T(18) + D(18) * 0.45, En(18) + 0.3, 0.2)
        if k == 8:
            pop(fr, S_("come", "\"Come.\"", 110, fg=(220, 110, 30)), SXR(), SY(), ta, T(21) - 0.1, En(21) + 1.2, 0.2)
            st = pw.state(ta)
            if st and within(ta, e["out"] + 1.1, e["out"] + 1.9): splash(fr, ta, cam, st["x"], SURF, e["out"] + 1.1, 0.5, 0.8)
            pop(fr, S_("one", "One step...", 90, fg=(60, 100, 170)), SXL(), SY(), ta, T(23) + D(23) * 0.25, T(23) + D(23) * 0.42, 0.15)
            pop(fr, S_("two", "Two steps...", 90, fg=(60, 100, 170)), SXL(), SY(), ta, T(23) + D(23) * 0.42, T(23) + D(23) * 0.58, 0.15)
            pop(fr, S_("three", "Three steps!", 90, fg=(220, 110, 30)), SXL(), SY(), ta, T(23) + D(23) * 0.58, En(23) + 0.3, 0.15)
        if k == 9:
            pop(fr, S_("wind", "Whoosh!", 100, fg=(60, 100, 170)), SXL(), SY(), ta, T(24) + 0.2, T(24) + D(24) * 0.5, 0.2)
            pop(fr, S_("save", "\"Lord, save me!\"", 92, fg=(196, 60, 86)), SXL(), SY(), ta, T(25) - 0.1, En(25) + 0.9, 0.2)
            pop(fr, S_("caught", "Jesus caught him!", 90, fg=(220, 110, 30)), SXL(), SY(), ta, e["catch"], En(26) + 0.4, 0.2)
            pop(fr, S_("wild", "Boisterous = wild!", 84, fg=(60, 100, 170)), SXR(), SY(), ta, T(28) + 0.1, T(28) + D(28) * 0.3, 0.2)
            pop(fr, S_("look", "Look to Jesus!", 92, fg=(70, 130, 60)), SXR(), SY(), ta, T(28) + D(28) * 0.75, En(28) + 0.3, 0.2)
            if within(ta, e["catch"], e["catch"] + 0.9): splash(fr, ta, cam, J_X - 260, SURF, e["catch"], 0.45, 0.9)
        if k == 10:
            pop(fr, S_("ceased", "The wind stopped!", 90, fg=(70, 130, 60)), SXR(), SY(), ta, T(29) + D(29) * 0.7, En(29) + 0.6, 0.2)
            pop(fr, S_("shh", "Shhh...", 100, fg=(60, 100, 170)), SXL(), SY(), ta, T(30) + D(30) * 0.65, En(30) + 0.3, 0.2)
            pop(fr, S_("son", "\"Thou art the Son of God!\"", 80, fg=(220, 110, 30)), SXC(), SY(), ta, T(32) - 0.1, En(32) + 1.0, 0.2)
            pop(fr, S_("truly", "Truly!", 104, fg=(196, 60, 86)), SXR(), SY(), ta, T(33) + 0.1, T(33) + D(33) * 0.4, 0.2)
            if within(ta, T(31) + 0.5, En(33)): hearts(fr, ta, cam, cx + 300, gy - 400, T(31) + 0.5, En(33), n=8, spread=300)

    def tilt(ta): return math.sin(ta * 1.4) * (0.4 + 2.2 * storm(ta))
    pipc = ("cam", 420, 440, 2.5, 435, 430, 2.7)
    boatc = ("cam", MX + 250, 860, 1.55, MX + 300, 860, 1.65)
    bothc = ("cam", 1700, 900, 1.15, 1750, 900, 1.22)
    if cold:
        shots = {1: ("cam", 1500, 850, 1.0, J_X - 100, 950, 1.5), 2: ("cam", 1650, 900, 1.25, 1800, 920, 1.4)}
        if VERT: shots = {1: ("cam", J_X, 950, 1.0, J_X, 950, 1.1), 2: ("cam", 1850, 950, 1.0, 1950, 950, 1.05)}
    elif k == 7:
        shots = {14: ("cam", 1440, 820, 1.0, 1500, 850, 1.1), 15: ("actor", "Disciple", 2.0), 16: boatc, 17: ("cam", J_X, 960, 1.9, J_X, 960, 2.05), 18: pipc}
    elif k == 8:
        shots = {19: ("cam", MX + 400, 900, 1.6, MX + 450, 900, 1.7), 20: ("cam", 1070, 990, 2.0, 1070, 990, 2.1), 21: ("cam", J_X, 960, 2.0, J_X, 960, 2.1),
                 22: ("cam", BOW_R, 920, 1.35, 1800, 930, 1.35), 23: ("cam", 1800, 930, 1.35, 1880, 930, 1.45)}
        if VERT:
            shots = {19: ("cam", MX + 450, 900, 1.0, MX + 450, 900, 1.05), 20: ("cam", 1070, 990, 1.3, 1070, 990, 1.35), 21: ("cam", J_X - 40, 940, 1.25, J_X - 40, 940, 1.3),
                     22: ("cam", BOW_R + 80, 920, 1.0, 1880, 930, 1.0), 23: ("cam", 1980, 930, 1.0, 2000, 930, 1.05)}
    elif k == 9:
        shots = {24: ("cam", 1800, 930, 1.3, 1900, 1000, 1.7), 25: ("cam", J_X - 260, 1060, 2.2, J_X - 260, 1060, 2.35), 26: ("cam", 2000, 980, 1.6, 2000, 980, 1.7),
                 27: ("cam", 2020, 980, 1.9, 2020, 980, 2.0), 28: pipc}
        if VERT:
            shots = {24: ("cam", 1950, 950, 1.0, 1950, 980, 1.15), 25: ("cam", J_X - 250, 1040, 1.45, J_X - 250, 1040, 1.5), 26: ("cam", 2020, 980, 1.15, 2020, 980, 1.2),
                     27: ("cam", 2020, 980, 1.3, 2020, 980, 1.35), 28: ("cam", 400, 420, 1.8, 400, 420, 1.9)}
    else:
        shots = {29: ("cam", 1600, 880, 1.1, 1300, 860, 1.15), 30: ("cam", 1440, 760, 1.0, 1440, 740, 1.06), 31: boatc, 32: ("actor", "Disciple", 2.0),
                 33: pipc}
    first, last = E.SCENE_LINES[k]
    return TiltScene(b, acts, first, last, shots=shots, fx=fx, tilt=tilt, bg2=b2, mix=mix, clouds=0, amb=("sparkle",) if k == 10 else ())


# ================= wide lake shots =================
def build_wide(k):
    if k == 5:
        b = bg("lake_dusk", lambda: S.galilee("dusk")); b2 = bg("lake_storm", lambda: S.galilee("storm"))
        mix = lambda ta: seg(ta, T(10), T(10) + 3.5)
        WL = 900
        pos = lambda ta: (1500 + math.sin(ta * 0.6) * 160 + seg(ta, T(11), En(11)) * 200, 1100 + math.sin(ta * 2.0) * 50 * storm(ta) + math.sin(ta * 1.3) * 6)
    else:   # k 6: fourth watch: Jesus far away walking on the sea toward the boat
        b = bg("lake_storm", lambda: S.galilee("storm")); b2 = mix = None
        WL = 700
        pos = lambda ta: (1000 + math.sin(ta * 0.8) * 60, 1040 + math.sin(ta * 2.0) * 40 + math.sin(ta * 3.1) * 12)
    sc = WL / 2540
    water = lambda ta: (0.70 - 0.06 * storm(ta), 4 + 18 * storm(ta) * sc * 2, 0.5 + 1.5 * storm(ta))
    boat = Boat(WL, pos, lambda ta: (1.0, sail_st(ta)), z0=1000, dark=0.8, water=water)
    for name, (h, rx, seed) in CREW.items():
        def f(ta, n=name, rx=rx):
            return dict(rx=rx * sc, mood="worried" if storm(ta) > 0.4 else "happy", arms="out" if storm(ta) > 0.6 and int(ta + rx) % 2 else "down", look=1)
        boat.add(name, h * sc, f, seed=seed)
    acts = boat.finish()
    if k == 6:
        jh = 300
        def jes(ta):
            x, _ = path(ta, [(T(12) - 1, 2950, 0), (En(13) + 1, 1900, 0)])
            return dict(x=x, y=1130, surf=1126, walk=True, look=-1, mood="happy", arms="down", glow=0.35, z=1200)
        acts.append(WaterP("Jesus", jh, jes, speaker="Jesus", seed=6))
        acts.append(Bird(110, hover(560, 400, 110, 1.0)))
    else:
        acts.append(Bird(120, hover(560, 330, 120, 1.0)))
    stk = {}
    def fx(fr, ta, cam):
        water_fx(fr, ta, storm(ta), seed=3, light=[T(10) + D(10) * 0.8, T(11) + D(11) * 0.55] if k == 5 else None)
        if k == 5:
            if "a" not in stk:
                stk["a"] = sticker("Tossed with waves!", 90, fg=(60, 100, 170)); stk["b"] = sticker("Contrary = against!", 84, fg=(60, 100, 170)); stk["c"] = sticker("Whoosh!", 104)
            pop(fr, stk["a"], SXR(), SY(), ta, T(10) + D(10) * 0.5, En(10) + 0.3, 0.2)
            pop(fr, stk["b"], SXC(), E.OH - 170, ta, T(11) + 0.1, T(11) + D(11) * 0.35, 0.2)
            pop(fr, stk["c"], SXC(), E.OH - 170, ta, T(11) + D(11) * 0.85, En(11) + 0.4, 0.2)
        else:
            if "a" not in stk:
                stk["a"] = sticker("The fourth watch", 90, fg=(60, 100, 170)); stk["b"] = sticker("Walking on the sea!", 88, fg=(220, 110, 30))
            pop(fr, stk["a"], SXL(), SY(), ta, T(12) + 0.2, T(12) + D(12) * 0.6, 0.2)
            pop(fr, stk["b"], SXL(), SY(), ta, T(13) + D(13) * 0.6, En(13) + 0.3, 0.2)
    if k == 5:
        shots = {10: ("cam", 1500, 820, 1.1, 1550, 850, 1.3), 11: ("cam", 560, 420, 2.4, 600, 430, 2.5)}
    else:
        shots = {12: ("cam", 1440, 810, 1.0, 1700, 850, 1.2), 13: ("cam", 1440, 810, 1.0, 1440, 820, 1.08)}
    tilt = (lambda ta: math.sin(ta * 1.3) * 2.6 * storm(ta))
    first, last = E.SCENE_LINES[k]
    return TiltScene(b, acts, first, last, shots=shots, fx=fx, tilt=tilt, bg2=b2, mix=mix, clouds=0)


# ================= the shore (crowd fed, disciples sail away) =================
SL = 1300; SSC = SL / 2540
CROWD_BACK = [("Bartimaeus", 2380, 1050, 400), ("Mom", 2530, 1040, 390), ("Girl", 2660, 1040, 270), ("Jesse", 2790, 1030, 400)]
CROWD_FRONT = [("Woman", 2030, 1235, 470), ("Boy", 2180, 1225, 330), ("Dad", 2330, 1215, 480), ("Hannah", 2480, 1205, 340), ("Neighbor", 2640, 1200, 480)]


def hill_cover(lst):
    pts = sorted((x, y - 0.13 * h) for _, x, y, h in lst)
    x0 = pts[0][0] - 240
    def line_y(x):
        if x <= pts[0][0]: return pts[0][1] + (pts[0][0] - x) * 0.18
        if x >= pts[-1][0]: return pts[-1][1]
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if xa <= x <= xb: return lerp(ya, yb, (x - xa) / max(1, xb - xa))
    rnd = random.Random(int(x0))
    tufts = [(rnd.uniform(x0 + 40, WW + 40), rnd.uniform(-6, 10), rnd.uniform(18, 34), rnd.uniform(-8, 8)) for _ in range(140)]
    def draw(fr, ta, cam):
        bgimg = getattr(E, "CUR_BG", None)
        if bgimg is None: return
        top = [W2S(cam, x, line_y(x) + 6 * math.sin(x * 0.05)) for x in np.linspace(x0, WW + 80, 60)]
        poly = top + [W2S(cam, WW + 80, WH + 400), W2S(cam, x0, WH + 400)]
        m = Image.new("L", fr.size, 0); ImageDraw.Draw(m).polygon(poly, fill=255)
        m = m.filter(ImageFilter.GaussianBlur(max(1, 1.5 * cam[2])))
        fr.paste(bgimg, (0, 0), m)
        d = ImageDraw.Draw(fr, "RGBA")
        for tx, dy, ln, lean in tufts:
            ty = line_y(tx) + 6 * math.sin(tx * 0.05) + dy
            sx, sy = W2S(cam, tx, ty)
            if not (0 <= sx < fr.width and 0 <= sy < fr.height): continue
            c = bgimg.getpixel((int(sx), min(fr.height - 1, int(sy + 6 * cam[2]))))
            c = tuple(int(v * 0.8) for v in c[:3])
            d.line([(sx, sy), (sx + lean * cam[2], sy - ln * cam[2])], fill=c + (255,), width=max(2, int(3 * cam[2])))
    return draw


def basket_sprite(w=120):
    im = Image.new("RGBA", (w, int(w * 0.8)), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA"); h = im.height
    d.ellipse([w * 0.12, h * 0.05, w * 0.88, h * 0.38], fill=(236, 196, 120, 255))
    for i, c in enumerate([(220, 170, 96), (200, 150, 80)]):
        d.ellipse([w * (0.2 + i * 0.3), h * 0.02, w * (0.5 + i * 0.3), h * 0.3], fill=c + (255,))
    d.polygon([(w * 0.06, h * 0.22), (w * 0.94, h * 0.22), (w * 0.82, h * 0.98), (w * 0.18, h * 0.98)], fill=(176, 120, 64, 255), outline=(110, 72, 36, 255))
    for k in range(1, 5): d.line([(w * 0.1, h * (0.22 + k * 0.17)), (w * 0.9, h * (0.22 + k * 0.17))], fill=(130, 86, 44, 255), width=max(2, w // 40))
    return im


def build_shore(k):
    b = bg("shore_day", lambda: S.galilee("day", True)); b2 = bg("shore_sunset", lambda: S.galilee("sunset", True))
    mix = lambda ta: seg(ta, T(7), En(7))
    def pos(ta):
        x = path(ta, [(T(6) + D(6) * 0.55, 1050, 0), (En(7) + 1, 380, 0)])[0]
        return x, 1080 + math.sin(ta * 1.3) * 7
    sail = lambda ta: (seg(ta, T(6) + D(6) * 0.4, T(6) + D(6) * 0.4 + 2.5), 0.0)
    boat = Boat(SL, pos, sail, z0=1000, water=lambda ta: (0.74, 5, 0.5))
    t_board = [T(6) + 0.3 + i * 0.6 for i in range(4)]
    for i, (name, rx) in enumerate((("James", -470), ("John", -300), ("Andrew", 90), ("Peter", 290))):
        h = CREW[name][0] * 0.8
        def f(ta, n=name, rx=rx, i=i):
            if ta < t_board[i] + 1.0: return None
            s = dict(rx=rx, mood="happy", arms=None, look=1)
            if ta > En(6): s.update(arms="wave" if int(ta * 2 + i) % 2 else "up", mood="joy")
            return s
        boat.add(name, h, f, seed=CREW[name][2])
    acts = boat.finish()
    # disciples walking from the beach into the boat
    for i, (name, rx) in enumerate((("James", -470), ("John", -300), ("Andrew", 90), ("Peter", 290))):
        h = CREW[name][0] * 0.8
        def w(ta, rx=rx, i=i, h=h):
            if ta < T(5) - 1 or ta >= t_board[i] + 1.0: return None
            x0 = 1700 + i * 55
            if ta < t_board[i]:
                return dict(x=x0, y=1560 + i * 8, look=-1, mood="happy", arms="down", z=1560 + i)
            p = (ta - t_board[i]) / 1.0
            cx, gy = pos(ta)
            return dict(x=lerp(x0, cx + rx, ease(p)), y=lerp(1560 + i * 8, gy + 0.24 * h, ease(p)) - math.sin(p * math.pi) * 90, walk=True, look=-1, z=1430 + i)
        acts.append(Person(name, h, w, speaker="w" + name, seed=CREW[name][2]))
    def jes(ta):
        s = dict(x=2000, y=1330, look=1 if ta < T(6) else -1, mood="happy", arms="down", z=1350)
        if n_in(ta, 5): s["arms"] = "out" if int(ta / 1.6) % 2 else "talk2"
        if within(ta, T(6), T(6) + D(6) * 0.5): s["arms"] = "point_l"
        if ta > T(6) + D(6) * 0.5: s["arms"] = "wave" if int(ta * 2) % 2 else "up"
        return s
    acts.append(Person("Jesus", 560, jes, speaker="Jesus", seed=6))
    for row, lst in enumerate((CROWD_BACK, CROWD_FRONT)):
        for i, (n, x, y, h) in enumerate(lst):
            def f(ta, x=x, y=y, i=i, h=h):
                s = dict(x=x + math.sin(ta * 1.5 + i) * 3, y=y + h * 0.28, look=-1, mood="joy" if n_in(ta, 5) else "happy", arms="down", z=y)
                return s
            acts.append(Person(n, h, f, speaker="cr%d%d" % (row, i), seed=50 + row * 10 + i))
        acts.append(Layer(hill_cover(lst), max(y for _, _, y, _ in lst) + 0.5))
    bk = basket_sprite(130)
    for i, (x, y) in enumerate([(2110, 1300), (2420, 1280), (2720, 1270)]):
        acts.append(Sprite(bk, (lambda ta, x=x, y=y: dict(x=x, y=y, z=y + 60))))
    acts.append(Bird(110, flight([(T(5) - 1, 3100, 250), (T(5) + 3, 2500, 330), (En(6), 1400, 300), (En(7) + 1, 700, 330)], 110)))
    s1 = sticker("5 loaves + 2 fishes!", 84, fg=(220, 110, 30)); s2 = sticker("12 baskets left over!", 84, fg=(70, 130, 60))
    s3 = sticker("Into the ship!", 92, fg=(60, 100, 170)); s4 = sticker("The Sea of Galilee", 86, fg=(60, 100, 170)); s5 = sticker("Off they go!", 96, fg=(220, 110, 30))
    def fx(fr, ta, cam):
        pop(fr, s1, SXL(), SY(), ta, T(5) + D(5) * 0.3, T(5) + D(5) * 0.62, 0.2)
        pop(fr, s2, SXL(), SY(), ta, T(5) + D(5) * 0.66, En(5) + 0.3, 0.2)
        pop(fr, s3, SXL(), SY(), ta, T(6) + 0.3, T(6) + D(6) * 0.6, 0.2)
        pop(fr, s4, SXL(), SY(), ta, T(7) + D(7) * 0.35, T(7) + D(7) * 0.7, 0.2)
        pop(fr, s5, SXL(), SY(), ta, T(7) + D(7) * 0.85, En(7) + 0.3, 0.2)
    shots = {5: ("cam", 2300, 1000, 1.35, 2200, 1000, 1.45), 6: ("cam", 1500, 950, 1.25, 1300, 930, 1.2), 7: ("cam", 1200, 860, 1.05, 900, 860, 1.12)}
    first, last = E.SCENE_LINES[k]
    return Scene(b, acts, first, last, shots=shots, fx=fx, bg2=b2, mix=mix, amb=("birds", "water"), clouds=0)


# ================= Jesus prays alone on the mountain =================
def build_mountain():
    b = bg("shore_sunset", lambda: S.galilee("sunset", True)); b2 = bg("shore_dusk", lambda: S.galilee("dusk", True))
    mix = lambda ta: seg(ta, T(8) + D(8) * 0.6, T(9) + 2)
    def jes(ta):
        x, _ = path(ta, [(T(8) - 0.5, 2050, 0), (T(8) + D(8) * 0.5, 2560, 0)])
        y = 1030 - (x - 2050) / 510 * 100
        s = dict(x=x, y=y, look=1, mood="happy", arms="down", walk=ta < T(8) + D(8) * 0.5, z=y)
        if ta > T(8) + D(8) * 0.55: s.update(arms="pray", eyes="closed" if int(ta * 0.5) % 3 else "open", look=0, mood="happy", glow=0.2)
        return s
    acts = [Person("Jesus", 330, jes, speaker="Jesus", seed=6)]
    acts.append(Bird(120, flight([(T(8) - 1, -200, 260), (T(8) + 3, 600, 350), (T(9), 820, 380), (En(9) + 1, 900, 360)], 120)))
    s1 = sticker("All alone, to pray", 86, fg=(60, 100, 170)); s2 = sticker("Praying = talking to God", 76, fg=(220, 110, 30)); s3 = sticker("Anytime, anywhere!", 86, fg=(70, 130, 60))
    def fx(fr, ta, cam):
        pop(fr, s1, SXL(), SY(), ta, T(8) + D(8) * 0.55, En(8) + 0.3, 0.2)
        pop(fr, s2, SXC(), E.OH - 170, ta, T(9) + 0.1, T(9) + D(9) * 0.45, 0.2)
        pop(fr, s3, SXC(), E.OH - 170, ta, T(9) + D(9) * 0.6, En(9) + 0.3, 0.2)
    shots = {8: ("cam", 2300, 850, 1.3, 2520, 830, 1.9), 9: ("cam", 840, 470, 2.4, 1500, 700, 1.2)}
    return Scene(b, acts, 8, 9, shots=shots, fx=fx, bg2=b2, mix=mix, amb=("sparkle",), clouds=0)


# ================= the other side (Gennesaret) =================
def build_arrive():
    b = bg("shore_day_l", lambda: S.galilee("day", True).transpose(Image.FLIP_LEFT_RIGHT))   # shore on the LEFT (bow is on the left)
    WL = 1100; sc = WL / 2540
    pos = lambda ta: (path(ta, [(T(34) - 1, 2400, 0), (En(34) + 2.5, 1450, 0)])[0], 1120 + math.sin(ta * 1.3) * 6)
    boat = Boat(WL, pos, lambda ta: (1.0, 0.0), z0=1000, water=lambda ta: (0.72, 5, 0.5))
    for name, (h, rx, seed) in CREW.items():
        boat.add(name, h * sc, (lambda ta, rx=rx: dict(rx=rx * sc, mood="joy", arms="down", look=-1)), seed=seed)
    boat.add("Jesus", 720 * sc, lambda ta: dict(rx=480 * sc / 0.55 * 0.55, mood="happy", arms="down", look=-1), speaker="Jesus", seed=6)
    acts = boat.finish()
    acts.append(Bird(110, flight([(T(34) - 1, 2900, 380), (En(34) + 2, 2300, 430)], 110)))
    st = sticker("The land of Gennesaret", 84, fg=(70, 130, 60))
    def fx(fr, ta, cam): pop(fr, st, SXR(), SY(), ta, T(34) + D(34) * 0.5, En(34) + 0.6, 0.2)
    shots = {34: ("cam", 1700, 860, 1.15, 1500, 860, 1.25)}
    return Scene(b, acts, 34, 34, shots=shots, fx=fx, amb=("birds", "sparkle"), clouds=2)


# ================= Pip's meadow =================
def build_meadow(k):
    b = bg("meadow", bgs2.meadow)
    if k == 2:
        def bird(ta):
            if ta < T(3) - 0.2:
                x, y = path(ta, [(T(3) - 2.5, 3200, 300), (T(3) - 0.2, 1950, 896)])
                return dict(x=x, y=y, fly=True, flip=True, size=170)
            if ta < En(4) - 1.3:
                s = dict(x=1950, y=896, size=170, mood="joy")
                if within(ta, T(3) + D(3) * 0.3, T(3) + D(3) * 0.5): s["hop"] = 16
                if within(ta, T(4) + D(4) * 0.8, En(4) - 1.3): s["hop"] = 12
                return s
            x, y = path(ta, [(En(4) - 1.3, 1950, 896), (En(4) + 0.6, 3300, 150)])
            return dict(x=x, y=y, fly=True, size=170)
        s1 = sticker("Walking on water?!", 90, fg=(220, 110, 30)); s2 = sticker("How did it happen?", 86, fg=(196, 60, 86))
        s3 = sticker("Let's find out!", 92, fg=(60, 100, 170)); s4 = sticker("Matthew 14", 100, fg=(60, 100, 170)); s5 = sticker("Here we go!", 100, fg=(220, 110, 30))
        def fx(fr, ta, cam):
            pop(fr, s1, 640, 260, ta, T(3) + D(3) * 0.4, T(3) + D(3) * 0.72, 0.2)
            pop(fr, s2, 640, 260, ta, T(3) + D(3) * 0.74, En(3) + 0.2, 0.2)
            pop(fr, s3, 640, 260, ta, T(4) + 0.1, T(4) + D(4) * 0.3, 0.2)
            pop(fr, s4, 640, 260, ta, T(4) + D(4) * 0.32, T(4) + D(4) * 0.75, 0.2)
            pop(fr, s5, 640, 260, ta, T(4) + D(4) * 0.77, En(4) + 0.3, 0.2)
        shots = {3: ("cam", 1950, 820, 2.0, 1980, 830, 2.4), 4: ("cam", 1980, 830, 2.4, 1500, 900, 1.2)}
        return Scene(b, [Bird(170, bird)], 3, 4, shots=shots, amb=("butterflies", "birds"), clouds=3, fx=fx)
    q1 = sticker("What was Jesus walking on?", 76, fg=(60, 100, 170)); q2 = sticker("Who climbed out of the boat?", 74, fg=(60, 100, 170))
    q3 = sticker("What did Peter cry?", 84, fg=(60, 100, 170))
    lake = S.galilee("day").convert("RGBA").crop((700, 500, 2180, 1400))
    jj = portrait("Jesus", 700, "out", "happy"); lake.alpha_composite(jj, (lake.width // 2 - jj.width // 2, lake.height - jj.height - 60))
    c1 = card(lake, 660, 440, bgc=(214, 230, 246), label="The water!")
    c2 = card(portrait("Peter", 520, "out", "joy"), 520, 440, label="Peter!")
    c3 = card(portrait("Peter", 520, "up", "worried"), 620, 440, label="Lord, save me!")
    l1 = sticker("Look to Jesus!", 104, fg=(70, 130, 60)); l2 = sticker("\"Lord, help me!\"", 96, fg=(196, 60, 86))
    thx = sticker("Thanks for watching!", 84, fg=(220, 110, 30))
    end = sticker("The End", 110); see = sticker("See you next time!", 60, fg=(60, 100, 170))
    def qa(fr, ta, n, q, a, ay=600, cut=0.55, q0=0.05):
        pop(fr, q, 700, 230, ta, T(n) + D(n) * q0, T(n) + D(n) * cut, 0.2)
        pop(fr, a, 700, ay, ta, T(n) + D(n) * (cut + 0.02), En(n) + 0.2, 0.2)
    def bird(ta):
        wave = ta > T(39) + 0.5 * D(39)
        if ta > En(39) + 6.0:
            x, y = path(ta, [(En(39) + 6.0, 1950, 896), (En(39) + 8.5, 3300, 200)]); return dict(x=x, y=y, fly=True, size=170)
        return dict(x=1950, y=896, size=170, mood="joy", wing="wave" if (wave and int(ta * 4) % 2) else None,
                    hop=10 if within(ta, T(37) + D(37) * 0.7, En(37)) else 0)
    def fx(fr, ta, cam):
        qa(fr, ta, 35, q1, c1, 620, 0.66, 0.4); qa(fr, ta, 36, q2, c2, 600, 0.6); qa(fr, ta, 37, q3, c3, 600, 0.5)
        pop(fr, l1, 700, 260, ta, T(38) + 0.25 * D(38), T(38) + 0.5 * D(38))
        pop(fr, l2, 700, 260, ta, T(38) + 0.52 * D(38), En(38) + 0.2)
        if within(ta, T(38) + D(38) * 0.6, En(38)): hearts(fr, ta, cam, 1500, 1100, T(38) + D(38) * 0.6, En(38), n=8, spread=500)
        pop(fr, thx, 700, 260, ta, T(39) + 0.02 * D(39), T(39) + 0.7 * D(39))
        pop(fr, end, 760, 300, ta, En(39) + 1.2, En(39) + E.TAIL)
        pop(fr, see, 760, 470, ta, En(39) + 2.0, En(39) + E.TAIL)
    shots = {35: ("cam", 1700, 850, 1.9, 1750, 840, 2.0), 36: ("cam", 1700, 850, 1.9, 1750, 840, 2.0), 37: ("cam", 1700, 850, 1.9, 1750, 840, 2.0),
             38: ("cam", 1800, 830, 2.0, 1700, 860, 1.6), 39: ("cam", 1950, 840, 2.0, 1300, 900, 1.0)}
    return Scene(b, [Bird(170, bird)], 35, 39, shots=shots, amb=("butterflies", "birds", "petals"), clouds=3, fx=fx)


# ---------- build ----------
def build(k):
    if k == 0:
        b = bg("shore_day", lambda: S.galilee("day", True))
        boat = Boat(SL, lambda ta: (1050, 1080 + math.sin(ta * 1.3) * 7), lambda ta: (1.0, 0.0), z0=1000, water=lambda ta: (0.74, 5, 0.5))
        acts = boat.finish()
        title = sticker("Jesus Walks on Water", 104); sub = sticker("Peter steps out of the boat!", 60, fg=(60, 100, 170))
        def bird(ta):
            x, y = path(ta, [(-5, -200, 300), (-3, 700, 400), (-1.2, 1050 - SL * 0.06 + 40, 1080 - 0.38 * SL)])
            return dict(x=x, y=y, fly=ta < -1.2, size=110, z=1500)
        def fx(fr, ta, cam):
            pop(fr, title, E.OW / 2, 300, ta, -4.4, -0.6, 0.4); pop(fr, sub, E.OW / 2, 465, ta, -3.6, -0.6, 0.4)
        return Scene(b, acts + [Bird(110, bird)], None, None, amb=("birds", "water"), clouds=0, fx=fx)
    if k == 1: return build_mid(1, cold=True)
    if k in (2, 12): return build_meadow(k)
    if k == 3: return build_shore(3)
    if k == 4: return build_mountain()
    if k in (5, 6): return build_wide(k)
    if k in (7, 8, 9, 10): return build_mid(k)
    if k == 11: return build_arrive()


E.build = build

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "sheet":
        a, bb, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        fr_at = float(sys.argv[5]) if len(sys.argv) > 5 else 0.6
        lines = [n for n in sorted(E.L) if a <= n <= bb]
        sheet = Image.new("RGB", (6 * 480, ((len(lines) + 5) // 6) * 270)); cache = {}
        for i, n in enumerate(lines):
            k = [k for k, (x, y) in E.SCENE_LINES.items() if x <= n <= y][0]
            if k not in cache: cache = {k: build(k)}
            fr = cache[k].frame(T(n) + fr_at * D(n))
            ImageDraw.Draw(fr).text((20, 10), str(n), fill=(255, 255, 0), font=E.CAPF)
            sheet.paste(fr.resize((480, 270)), ((i % 6) * 480, (i // 6) * 270))
        sheet.save(out, quality=80)
    elif cmd == "frame":
        k, t, out = int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
        build(k).frame(t).save(out, quality=88)
    else:
        for k in [int(x) for x in cmd.split(",")]:
            E.render(k)
