"""Corner mini-game for the rounds format: a small pixel-art "arena" where a contestant faces the round's catastrophe.

Original art drawn in code (sprites as character maps), so nothing is borrowed from any existing game.
It only pops up where the block has room: the lines drawn on notebook paper (no real-footage beat), centred in
the free middle of the frame. The game clock runs over the whole block, so each time it reappears the fight has
moved on; its result (survived +1 / knocked out) matches the scoreboard.

  python pixelfight.py sample --block runs/<channel>/<week>/blocks/<id>.json --out sample.mp4
"""
import argparse
import math
import os
import random
import subprocess

from PIL import Image, ImageDraw, ImageFont

FPS = 30
LW, LH = 160, 90          # logical pixels
SC = 3                    # upscale (nearest) -> 480x270
PAD = 14                  # room for the ink frame + shadow (output px)
OW, OH = LW * SC + 2 * PAD + 10, LH * SC + 2 * PAD + 40   # + shadow + label tab
INK = (26, 26, 26, 255)
ACCENT = (255, 122, 61, 255)

# ---------------------------------------------------------------- sprites (char maps)
FROG = [
    "....oo......oo..",
    "...oWKo....oWKo.",
    "..oooooooooooooo",
    ".oooooooooooooo.",
    "oommooooooooooo.",
    "ommmmooooooooooo",
    ".oooobbbbbbboooo",
    "..oobbbbbbbbbbo.",
    ".oo.bbbbbbbbb.oo",
    "oo...........ooo",
]
FROG_HOP = [
    "....oo......oo..",
    "...oWKo....oWKo.",
    "..oooooooooooooo",
    ".oooooooooooooo.",
    "oommooooooooooo.",
    "ommmmooooooooooo",
    ".oooobbbbbbboooo",
    "..oobbbbbbbbbbo.",
    "..o.o.......o.o.",
    ".o..o.......o..o",
]
FROG_PAL = {"o": (178, 116, 62), "m": (58, 38, 28), "W": (250, 250, 240), "K": (20, 20, 20), "b": (232, 204, 150)}
HEART = [".r.r.", "rrrrr", "rrrrr", ".rrr.", "..r.."]
SUN = [
    "..y..y..",
    "...yy...",
    "y.yyyy.y",
    ".yyyyyy.",
    ".yyyyyy.",
    "y.yyyy.y",
    "...yy...",
    "..y..y..",
]
CLOUD = [
    "....gggg..........",
    "..gggggggg..gggg..",
    ".gggggggggggggggg.",
    "gggggggggggggggggg",
    ".gggggggggggggggg.",
]


def blit(d, sprite, pal, x, y, tint=None, k=0.0, z=1):
    for j, row in enumerate(sprite):
        for i, ch in enumerate(row):
            if ch in pal:
                c = pal[ch]
                if tint and k > 0:
                    c = tuple(int(a + (b - a) * k) for a, b in zip(c, tint))
                d.rectangle([x + i * z, y + j * z, x + i * z + z - 1, y + j * z + z - 1], fill=c)


def lerp(a, b, u):
    return a + (b - a) * max(0.0, min(1.0, u))


# ---------------------------------------------------------------- the frog vs blizzard round
class FrogBlizzard:
    """Phases as fractions of the block (wood-frog block: heart stops early, ~2/3 of body water frozen,
    thaws in spring). Only facts from the checked block."""
    title, foe = "WOOD FROG", "BLIZZARD"
    result_frac, won = 0.90, True     # when SURVIVED lands (stage.py syncs the scoreboard +1 to it)
    big = [(0.79, 0.975)]             # stage.py zooms the arena to the centre here: the thaw countdown + the win

    def __init__(self, seconds):
        self.T = seconds
        r = random.Random(3)
        self.flakes = [(r.uniform(0, LW), r.uniform(0, LH), r.uniform(0.6, 1.4)) for _ in range(220)]
        self.font = ImageFont.load_default()

    def phase(self, t):
        u = t / self.T
        storm = lerp(0, 1, (u - 0.03) / 0.12) * (1 - lerp(0, 1, (u - 0.80) / 0.06))
        ice = lerp(0, 0.65, (u - 0.06) / 0.30) * (1 - lerp(0, 1, (u - 0.82) / 0.08))
        heart_on = not (0.14 <= u < 0.86)
        sun = lerp(0, 1, (u - 0.78) / 0.08)
        won = u >= 0.90
        return storm, ice, heart_on, sun, won

    def frame(self, t):
        storm, ice, heart_on, sun, won = self.phase(t)
        im = Image.new("RGBA", (LW, LH))
        d = ImageDraw.Draw(im)
        for y in range(LH):  # banded sky: darker in the storm, warmer at sunrise
            band = int(y / LH * 6) / 6
            d.line([(0, y), (LW, y)], fill=(int(lerp(80, 34, storm) + 70 * sun + 40 * band),
                                           int(lerp(120, 44, storm) + 45 * sun + 30 * band),
                                           int(lerp(180, 82, storm) + 10 * band)))
        if sun > 0:
            blit(d, SUN, {"y": (255, 214, 90)}, 128, int(lerp(60, 22, sun)), z=2)
        for x in range(LW):
            h = int(56 + 5 * math.sin(x / 11.0) + 2 * math.sin(x / 4.1))
            d.line([(x, h), (x, LH)], fill=(60, 84, 110))
        drift = int(4 * storm + 3 * ice)
        d.rectangle([0, 72 - drift, LW, LH], fill=(238, 244, 252))
        d.rectangle([0, 77, LW, LH], fill=(196, 214, 232))
        for x in range(0, LW, 7):
            d.point((x + (x // 7) % 3, 79), fill=(160, 186, 214))
        if storm > 0.05:
            g = int(lerp(150, 86, storm))
            blit(d, CLOUD, {"g": (g, g, g)}, int(14 + 8 * math.sin(t * 0.8)), 14, z=2)
            blit(d, CLOUD, {"g": (g - 10, g - 10, g - 10)}, int(90 - 6 * math.sin(t * 0.7)), 12, z=2)
        Z = 3                            # sprite zoom (logical px per sprite px)
        fx, fy = 56, 72 - drift - 10 * Z
        alive_free = heart_on and ice < 0.05
        ph = (t * 1.8) % 1.0
        jump = int(8 * math.sin(math.pi * ph / 0.5)) if alive_free and ph < 0.5 else 0
        blit(d, FROG_HOP if jump else FROG, FROG_PAL, fx, fy - jump, tint=(150, 200, 255), k=ice * 0.9, z=Z)
        if ice > 0.05:  # ice creeps over the frog's pixels (share = ice), then a block of ice around it
            r = random.Random(11)
            cells = [(fx + Z * i, fy + Z * j) for j in range(10) for i in range(16) if FROG[j][i] != "."]
            r.shuffle(cells)
            for (x, y) in cells[: int(len(cells) * ice)]:
                d.rectangle([x, y, x + Z - 1, y + Z - 1], fill=(214, 236, 255))
            if ice > 0.45:
                d.rectangle([fx - 4, fy - 5, fx + 16 * Z + 3, fy + 10 * Z + 1], outline=(170, 215, 255))
                d.line([(fx - 2, fy - 3), (fx + 4, fy - 3)], fill=(255, 255, 255))
        n = int(len(self.flakes) * (0.12 + 0.88 * storm))
        for i, (x0, y0, sp) in enumerate(self.flakes[:n]):
            y = (y0 + t * 16 * sp * (1 + storm)) % LH
            x = (x0 - t * (5 + 36 * storm) * sp) % LW
            d.point((int(x), int(y)), fill=(255, 255, 255))
        # HUD, two rows
        d.rectangle([0, 0, LW, 21], fill=(16, 18, 30))
        d.text((3, 0), self.title, font=self.font, fill=(255, 255, 255))
        d.text((LW - 3, 0), "VS " + self.foe, font=self.font, fill=(255, 170, 120), anchor="ra")
        d.rectangle([3, 13, 51, 18], outline=(255, 255, 255))
        d.rectangle([4, 14, 4 + int(46 * ice), 17], fill=(120, 190, 255))
        d.text((55, 10), f"ICE {int(round(ice * 100))}%", font=self.font, fill=(255, 255, 255))
        beat = heart_on and (int(t * 3) % 2 == 0 or ice < 0.05)
        blit(d, HEART, {"r": (230, 60, 60) if beat else (110, 110, 120)}, LW - 13, 12, z=2)
        d.text((LW - 16, 10), "BEATING" if heart_on else "PAUSED", font=self.font, fill=(255, 255, 255), anchor="ra")
        if won and (int(t * 4) % 2 == 0 or t / self.T > 0.95):
            d.rectangle([44, 22, 116, 34], fill=(16, 18, 30))
            d.text((80, 22), "SURVIVED +1", font=self.font, fill=(255, 214, 90), anchor="ma")
        return im


# ---------------------------------------------------------------- the arctic ground squirrel vs the deep freeze round
SQ_UP = [
    "...nn.......",
    "..nnnn......",
    "..nWKn......",
    "..nnnnb.....",
    "...nnn......",
    "..nnnnn.....",
    ".nnbbnnn..tt",
    ".nnbbnnn.ttt",
    ".nnbbnnnnttt",
    "..nnnnnnntt.",
    "..nn..nn....",
    ".nnn.nnn....",
]
SQ_BALL = [
    "...nnnnnn...",
    ".nnnnnnnnnn.",
    "nnnnnnnnntnn",
    "nnnnnnnnttnn",
    "nKnnnnnnttnn",
    "nnnbbnnnnnnn",
    ".nnbbbbnnnn.",
    "...nnnnnn...",
]
SQ_PAL = {"n": (176, 128, 74), "b": (232, 206, 160), "W": (250, 250, 240), "K": (20, 20, 20), "t": (120, 84, 50)}


def c2f(c):
    return c * 9 / 5 + 32


class SquirrelFreeze:
    """Synced to the checked block's lines (times = [(start, end)] per line, block.Block(...).times):
    0-1 hook, 2 hibernates, 3 core temp to about -3 C (1989 study), 4-7 supercooled, not ice (lowest -2.9),
    8 rewarms every few weeks and cools again, 9 frozen soil around the nest averages about -6 at its lowest,
    10 spring. Numbers on the HUD are the block's (-2.9 C body, -6 C soil); no new claims."""
    title, foe = "SQUIRREL", "DEEP FREEZE"
    WARM, LOW, SOIL = 36.0, -2.9, -6.0

    def __init__(self, seconds, times):
        self.T, self.L = seconds, times
        s = [a for a, _ in times]
        self.result_frac = min(0.97, (s[10] + 1.2) / seconds)
        self.won = True
        self.big = [(s[3] / seconds, min(times[4][1], s[3] + 9.0) / seconds)]   # the drop below 0 C + "doesn't freeze"
        r = random.Random(5)
        self.flakes = [(r.uniform(0, LW), r.uniform(0, LH), r.uniform(0.6, 1.4)) for _ in range(160)]
        self.crystals = [(r.randint(2, LW - 3), r.randint(50, LH - 3)) for _ in range(140)]
        self.font = ImageFont.load_default()

    def _u(self, t, i, j=None):
        a = self.L[i][0]
        b = self.L[j if j is not None else i][1]
        return max(0.0, min(1.0, (t - a) / max(0.1, b - a)))

    def body(self, t):
        if t < self.L[2][0]:
            return self.WARM
        if t < self.L[8][0]:   # 2..3: cool down to the record, then hover between -2.9 and about -2
            c = lerp(self.WARM, self.LOW, self._u(t, 2, 3) ** 0.7)
            if t > self.L[4][0]:
                c = self.LOW + 0.45 * (1 + math.sin(t * 0.9))
            return c
        if t < self.L[10][0]:  # 8: a short rewarming bout, then cool again
            u = self._u(t, 8, 9)
            k = math.sin(math.pi * min(1.0, u / 0.55)) if u < 0.55 else 0.0
            return self.LOW + 0.3 + (self.WARM - self.LOW) * k ** 0.6
        return lerp(self.LOW, self.WARM, self._u(t, 10) * 2)

    def frame(self, t):
        im = Image.new("RGBA", (LW, LH))
        d = ImageDraw.Draw(im)
        spring = self._u(t, 10)
        winter = lerp(0, 1, (t - self.L[1][0]) / 3.0) * (1 - spring)
        soil = self.SOIL * lerp(0, 1, (t - self.L[2][0]) / max(1, self.L[9][1] - self.L[2][0])) if spring < 1 else 0
        for y in range(0, 44):  # sky
            d.line([(0, y), (LW, y)], fill=(int(lerp(120, 40, winter) + 60 * spring), int(lerp(170, 50, winter) + 40 * spring),
                                           int(lerp(220, 90, winter))))
        if spring > 0:
            blit(d, SUN, {"y": (255, 214, 90)}, 132, int(lerp(40, 16, spring)), z=2)
        snow = int(6 * winter)
        d.rectangle([0, 44, LW, LH], fill=(96, 72, 52))                    # ground, cut away
        d.rectangle([0, 44 - snow, LW, 46], fill=(236, 242, 252) if winter > 0.1 else (110, 150, 80))
        frost = abs(soil) / 6.0                                              # soil frost creeps with the soil cold
        for i, (x, y) in enumerate(self.crystals[: int(len(self.crystals) * frost)]):
            d.point((x, y), fill=(200, 226, 255))
        d.ellipse([52, 58, 108, 84], fill=(60, 42, 30))                     # the nest chamber + tunnel
        d.rectangle([98, 44, 106, 66], fill=(60, 42, 30))
        d.ellipse([56, 74, 104, 86], fill=(170, 150, 90))                   # grass bedding
        c = self.body(t)
        warmth = max(0.0, min(1.0, (c - self.LOW) / (self.WARM - self.LOW)))
        if t < self.L[2][0] + 1.0 or spring > 0.5:                          # awake on the surface
            x = 70 + int(20 * math.sin(t * 1.3)) if spring > 0.5 else 30
            hop = int(3 * abs(math.sin(t * 6))) if spring > 0.5 else 0
            blit(d, SQ_UP, SQ_PAL, x, 44 - snow - 12 * 2 - hop, z=2)
        else:                                                                # curled up in the nest, cold tint
            blit(d, SQ_BALL, SQ_PAL, 68, 64, tint=(150, 200, 255), k=(1 - warmth) * 0.8, z=2)
            if self.L[8][0] < t < self.L[9][0] and warmth > 0.5:             # rewarming: shiver
                d.text((96, 56), "~", font=self.font, fill=(255, 170, 120))
        if winter > 0.05:
            n = int(len(self.flakes) * winter)
            for x0, y0, sp in self.flakes[:n]:
                y = (y0 + t * 18 * sp) % 44
                x = (x0 - t * 22 * sp) % LW
                d.point((int(x), int(y)), fill=(255, 255, 255))
        # HUD
        d.rectangle([0, 0, LW, 21], fill=(16, 18, 30))
        d.text((3, 0), self.title, font=self.font, fill=(255, 255, 255))
        d.text((LW - 3, 0), "VS " + self.foe, font=self.font, fill=(255, 170, 120), anchor="ra")
        below = c < 0
        d.text((3, 10), f"BODY {c2f(c):.0f}°F  {c:.1f}°C", font=self.font, fill=(120, 190, 255) if below else (255, 255, 255))
        if below and (int(t * 3) % 2 == 0):
            d.text((LW - 3, 10), "STILL LIQUID", font=self.font, fill=(255, 214, 90), anchor="ra")
        if self.L[9][0] <= t < self.L[10][0]:
            d.rectangle([2, LH - 12, 76, LH - 2], fill=(16, 18, 30))
            d.text((5, LH - 12), f"SOIL ~{c2f(self.SOIL):.0f}°F {self.SOIL:.0f}°C", font=self.font, fill=(200, 226, 255))
        if t >= self.result_frac * self.T and (int(t * 4) % 2 == 0 or t > self.result_frac * self.T + 1.5):
            d.rectangle([44, 50, 116, 62], fill=(16, 18, 30))
            d.text((80, 50), "SURVIVED +1", font=self.font, fill=(255, 214, 90), anchor="ma")
        return im


# ---------------------------------------------------------------- the naked mole-rat vs no oxygen round
MOLE = [
    "..pppppppppp....",
    ".pppppppppppppK.",
    "ppppppppppppppppW",
    "pppPpppPpppppppW.",
    ".pppppppppppppp..",
    "..p.p.....p.p....",
]
MOLE_PAL = {"p": (236, 170, 160), "P": (206, 136, 128), "K": (20, 20, 20), "W": (252, 248, 220)}


class MoleRatNoAir:
    """Synced to the checked block's lines: 0 hook (18 min, zero oxygen), 1 mice < 1 min, 2-3 colony underground,
    air runs low, 4 lab test: no oxygen, fuel switches glucose -> fructose, 5 fructose, 6 heart slows, stops moving,
    recovers, 7-8 aging study, 9 take. HUD numbers are the block's (18 min); no new claims."""
    title, foe = "MOLE-RAT", "NO OXYGEN"

    def __init__(self, seconds, times):
        self.T, self.L = seconds, times
        s = [a for a, _ in times]
        self.result_frac = min(0.97, (times[6][1] - 0.3) / seconds)
        self.won = True
        self.big = [(s[4] / seconds, min(times[6][1] + 0.8, s[4] + 12.0) / seconds)]   # the 18-minute test
        r = random.Random(7)
        self.bub = [(r.uniform(0, LW), r.uniform(30, LH), r.uniform(0.5, 1.5)) for _ in range(90)]
        self.font = ImageFont.load_default()

    def _u(self, t, i, j=None):
        a, b = self.L[i][0], self.L[j if j is not None else i][1]
        return max(0.0, min(1.0, (t - a) / max(0.1, b - a)))

    def frame(self, t):
        im = Image.new("RGBA", (LW, LH))
        d = ImageDraw.Draw(im)
        test = self._u(t, 4, 6)                      # 0..1 over the lab test
        in_test = self.L[4][0] <= t <= self.L[6][1]
        after = t > self.L[6][1]
        o2 = 1.0 - 0.5 * self._u(t, 3) if not in_test else max(0.0, 1 - test * 8)
        if after:
            o2 = min(1.0, 0.5 + (t - self.L[6][1]) / 2)
        d.rectangle([0, 0, LW, LH], fill=(92, 64, 46))                     # soil
        for x in range(0, LW, 5):
            d.point((x, 30 + (x * 7) % 50), fill=(110, 80, 58))
        d.rectangle([0, 52, LW, 74], fill=(52, 34, 24))                     # the tunnel
        d.ellipse([110, 46, 150, 80], fill=(52, 34, 24))
        n = int(len(self.bub) * o2)                                         # oxygen motes
        for x0, y0, sp in self.bub[:n]:
            x = (x0 + t * 6 * sp) % LW
            y = 54 + (y0 + t * 3 * sp) % 18
            d.point((int(x), int(y)), fill=(150, 210, 255))
        slow = 1.0 if not in_test else max(0.05, 1 - test * 1.6)          # stops moving in the test
        colony = 1 if in_test else 3
        for k in range(colony):
            x = int((10 + k * 56 + t * 12 * slow * (1 if k % 2 == 0 else -0.6)) % (LW - 50))
            blit(d, MOLE, MOLE_PAL, x, 55, tint=(150, 160, 200), k=(1 - o2) * 0.5 if in_test else 0, z=3)
        # HUD
        d.rectangle([0, 0, LW, 21], fill=(16, 18, 30))
        d.text((3, 0), self.title, font=self.font, fill=(255, 255, 255))
        d.text((LW - 3, 0), "VS " + self.foe, font=self.font, fill=(255, 170, 120), anchor="ra")
        d.rectangle([3, 13, 51, 18], outline=(255, 255, 255))
        d.rectangle([4, 14, 4 + int(46 * o2), 17], fill=(120, 190, 255))
        d.text((55, 10), f"O2 {int(round(o2 * 100))}%", font=self.font, fill=(255, 255, 255))
        if in_test:
            m = 18 * test
            d.text((LW - 3, 10), f"{int(m):02d}:{int((m % 1) * 60):02d} / 18:00", font=self.font, fill=(255, 214, 90), anchor="ra")
            fuel = "FUEL: FRUCTOSE" if t > self.L[4][0] + 0.55 * (self.L[4][1] - self.L[4][0]) else "FUEL: GLUCOSE"
            d.rectangle([2, LH - 12, 82, LH - 2], fill=(16, 18, 30))
            d.text((5, LH - 12), fuel, font=self.font, fill=(255, 214, 90) if "FRU" in fuel else (255, 255, 255))
            beat = int(t * (3 * slow + 0.6)) % 2 == 0
            blit(d, HEART, {"r": (230, 60, 60) if beat else (110, 110, 120)}, LW - 13, 76, z=2)
        if t >= self.result_frac * self.T and (int(t * 4) % 2 == 0 or t > self.result_frac * self.T + 1.5):
            d.rectangle([44, 22, 116, 34], fill=(16, 18, 30))
            d.text((80, 22), "SURVIVED +1", font=self.font, fill=(255, 214, 90), anchor="ma")
        return im


# ---------------------------------------------------------------- the tardigrade vs open space round
TARDI = [
    "...hhhhhhhhh...",
    ".hhhhhhhhhhhhh.",
    "hKhhhhhhhhhhhhh",
    "hhhhhhhhhhhhhhh",
    ".hhhhhhhhhhhhh.",
    ".l..l...l...l..",
    "ll.ll..ll..ll..",
]
TUN = [
    ".hhhhh.",
    "hhhhhhh",
    "hHhHhHh",
    "hhhhhhh",
    ".hhhhh.",
]
TARDI_PAL = {"h": (214, 186, 150), "H": (176, 146, 112), "K": (30, 24, 20), "l": (196, 164, 126)}
CAPSULE = [
    "....ssss....",
    "..ssssssss..",
    ".sswwwwwwss.",
    "sswwwwwwwwss",
    "sswwwwwwwwss",
    ".sswwwwwwss.",
    "..ssssssss..",
    "....ssss....",
]


class TardigradeSpace:
    """Synced to the checked block's lines: 0-1 hook (2007, open space, no suit), 2 water bears, 3 ten days on
    FOTON-M3 in low Earth orbit, 4-5 went up dried, as tuns, 6 vacuum + cosmic radiation: mostly survived,
    7 vacuum alone barely mattered, 8 full unfiltered sunlight: most died, 9 a few made it and reproduced, 10 take.
    The tun grid is a picture of 'most died / a few made it', not a count."""
    title, foe = "TARDIGRADE", "OPEN SPACE"

    def __init__(self, seconds, times):
        self.T, self.L = seconds, times
        s = [a for a, _ in times]
        self.result_frac = min(0.97, (s[9] + 0.5 * (times[9][1] - s[9])) / seconds)
        self.won = True
        self.big = [(s[8] / seconds, min(times[9][1] + 0.5, s[8] + 10.0) / seconds)]   # the Sun + the survivors
        r = random.Random(9)
        self.stars = [(r.randint(0, LW - 1), r.randint(22, 70), r.random()) for _ in range(70)]
        self.dead = r.sample(range(12), 10)      # sunlit group: most die
        self.font = ImageFont.load_default()

    def _u(self, t, i, j=None):
        a, b = self.L[i][0], self.L[j if j is not None else i][1]
        return max(0.0, min(1.0, (t - a) / max(0.1, b - a)))

    def frame(self, t):
        im = Image.new("RGBA", (LW, LH))
        d = ImageDraw.Draw(im)
        L = self.L
        orbit = t >= L[6][0] or t < L[2][0]
        d.rectangle([0, 0, LW, LH], fill=(8, 10, 24) if orbit else (40, 70, 60))
        if orbit:
            for x, y, k in self.stars:
                if (int(t * 2 + k * 10) % 7) != 0:
                    d.point((x, y), fill=(220, 220, 255))
            d.ellipse([-40, 70, LW + 40, 170], fill=(40, 110, 200))             # Earth's curve
            d.arc([-40, 70, LW + 40, 170], 180, 360, fill=(150, 210, 255))
        else:                                                                   # a damp moss cushion on Earth
            for x in range(0, LW, 3):
                h = 60 + int(6 * math.sin(x / 7.0) + 3 * math.sin(x / 2.3))
                d.line([(x, h), (x, LH)], fill=(60 + (x % 9) * 4, 110, 60))
        sun = self._u(t, 8) if t < L[10][0] else 1.0
        if t >= L[8][0]:                                                        # full sunlight: rays
            blit(d, SUN, {"y": (255, 230, 120)}, 142, 24, z=2)
            for k in range(6):
                y = 30 + k * 7
                d.line([(140, 32), (60, y + int(3 * math.sin(t * 5 + k)))], fill=(200, 170, 80))
        if t < L[4][0]:                                                         # awake, walking
            x = int(30 + 12 * math.sin(t * 0.8))
            step = int(t * 4) % 2
            spr = TARDI if step else [r.replace("l.l", ".ll") for r in TARDI]
            blit(d, spr, TARDI_PAL, x, 40, z=3)
        elif t < L[6][0]:                                                       # drying into a tun
            u = self._u(t, 4, 5)
            if u < 0.5:
                blit(d, TARDI, TARDI_PAL, 50, 40, tint=(150, 120, 90), k=u * 1.6, z=3)
            else:
                blit(d, TUN, TARDI_PAL, 66, 46, z=3)
                d.text((80, 68), "TUN", font=self.font, fill=(255, 214, 90), anchor="ma")
        else:                                                                   # in orbit: capsule + tun grid
            blit(d, CAPSULE, {"s": (170, 170, 180), "w": (60, 66, 80)}, 8, 30, z=2)
            for i in range(12):
                gx, gy = 36 + (i % 6) * 17, 30 + (i // 6) * 16
                dead = t >= L[8][0] + 0.8 + (self.dead.index(i) * 0.25 if i in self.dead else 0) and i in self.dead
                awake = t >= L[9][0] + 0.6 and i not in self.dead
                if awake:
                    blit(d, TARDI, TARDI_PAL, gx - 1, gy + 2, z=1)
                else:
                    blit(d, TUN, {"h": (110, 110, 116), "H": (80, 80, 86)} if dead else TARDI_PAL, gx, gy, z=2)
                if dead:
                    d.line([(gx, gy), (gx + 13, gy + 9)], fill=(230, 60, 60), width=2)
            if t >= L[9][0] + 1.2:                                              # the survivors reproduce: eggs
                for i in [j for j in range(12) if j not in self.dead]:
                    gx, gy = 36 + (i % 6) * 17, 30 + (i // 6) * 16
                    d.point((gx + 4, gy + 11), fill=(255, 255, 220))
                    d.point((gx + 7, gy + 11), fill=(255, 255, 220))
                    d.point((gx + 10, gy + 11), fill=(255, 255, 220))
        # HUD
        d.rectangle([0, 0, LW, 21], fill=(16, 18, 30))
        d.text((3, 0), self.title, font=self.font, fill=(255, 255, 255))
        d.text((LW - 3, 0), "VS " + self.foe, font=self.font, fill=(255, 170, 120), anchor="ra")
        if t >= L[3][0]:
            day = 1 + int(9 * self._u(t, 3, 9))
            d.text((3, 10), f"DAY {day}/10  FOTON-M3", font=self.font, fill=(255, 255, 255))
        ticks = []
        if t >= L[6][0]:
            ticks.append(("VACUUM", (120, 230, 140)))
        if t >= L[6][0] + 1.2:
            ticks.append(("RADIATION", (120, 230, 140)))
        if t >= L[8][0]:
            ticks.append(("SUN", (255, 120, 90)))
        if ticks:                                                               # exposure tags, bottom bar
            d.rectangle([0, LH - 12, LW, LH], fill=(16, 18, 30))
            x = 3
            for name, col in ticks:
                d.text((x, LH - 12), name, font=self.font, fill=col)
                x += int(self.font.getlength(name)) + 8
        if t >= self.result_frac * self.T and (int(t * 4) % 2 == 0 or t > self.result_frac * self.T + 1.5):
            d.rectangle([44, 64, 116, 76], fill=(16, 18, 30))
            d.text((80, 64), "SURVIVED +1", font=self.font, fill=(255, 214, 90), anchor="ma")
        return im


# ---------------------------------------------------------------- round 4: the long wait (shared bits)
class LineGame:
    """Base for games synced to the block's lines (times = [(start, end)] per line)."""
    title, foe = "", ""
    win_text, lose_text = "SURVIVED +1", "KNOCKED OUT"

    def __init__(self, seconds, times):
        self.T, self.L = seconds, times
        self.s = [a for a, _ in times]
        self.font = ImageFont.load_default()
        self.setup()

    def setup(self):
        pass

    def at(self, i, k=0.5):
        """A moment inside line i (k = share of the line), clamped to the block."""
        i = min(i, len(self.L) - 1)
        return self.L[i][0] + k * (self.L[i][1] - self.L[i][0])

    def window(self, i, j, cap=10.0):
        a = self.s[min(i, len(self.L) - 1)]
        return [(a / self.T, min(self.L[min(j, len(self.L) - 1)][1] + 0.5, a + cap) / self.T)]

    def _u(self, t, i, j=None):
        i = min(i, len(self.L) - 1)
        a, b = self.L[i][0], self.L[min(j if j is not None else i, len(self.L) - 1)][1]
        return max(0.0, min(1.0, (t - a) / max(0.1, b - a)))

    def hud(self, d, line2="", line2_col=(255, 255, 255), right2="", right2_col=(255, 214, 90)):
        d.rectangle([0, 0, LW, 21], fill=(16, 18, 30))
        d.text((3, 0), self.title, font=self.font, fill=(255, 255, 255))
        d.text((LW - 3, 0), "VS " + self.foe, font=self.font, fill=(255, 170, 120), anchor="ra")
        if line2:
            d.text((3, 10), line2, font=self.font, fill=line2_col)
        if right2:
            d.text((LW - 3, 10), right2, font=self.font, fill=right2_col, anchor="ra")

    def foot(self, d, text, col=(255, 214, 90)):
        w = int(self.font.getlength(text)) + 6
        d.rectangle([0, LH - 12, w, LH], fill=(16, 18, 30))
        d.text((3, LH - 12), text, font=self.font, fill=col)

    def result(self, d, t, y=64):
        r = self.result_frac * self.T
        if t >= r and (int(t * 4) % 2 == 0 or t > r + 1.5):
            txt = self.win_text if self.won else self.lose_text
            w = int(self.font.getlength(txt)) + 10
            d.rectangle([80 - w // 2, y, 80 + w // 2, y + 12], fill=(16, 18, 30))
            d.text((80, y), txt, font=self.font, fill=(255, 214, 90) if self.won else (255, 110, 90), anchor="ma")

    def sea(self, d, top=(20, 50, 90), bottom=(4, 10, 24), floor=None):
        for y in range(22, LH):
            u = (y - 22) / (LH - 22)
            d.line([(0, y), (LW, y)], fill=tuple(int(a + (b - a) * u) for a, b in zip(top, bottom)))
        if floor:
            for x in range(LW):
                h = int(80 + 2 * math.sin(x / 9.0) + math.sin(x / 3.1))
                d.line([(x, h), (x, LH)], fill=floor)


def fish(d, x, y, length, body, belly=None, eye=(230, 230, 230), tail=True, flip=False):
    """A side-on fish/whale shape from ellipses (length in logical px)."""
    h = max(4, length // 4)
    sgn = -1 if flip else 1
    d.ellipse([x, y, x + length, y + h], fill=body)
    if belly:
        d.ellipse([x + length // 6, y + h // 2, x + length - length // 5, y + h], fill=belly)
    tx = x if not flip else x + length
    if tail:
        d.polygon([(tx + sgn * 2, y + h // 2), (tx - sgn * h, y - 1), (tx - sgn * h, y + h + 1)], fill=body)
    ex = x + length - 6 if not flip else x + 5
    d.point((ex, y + h // 3), fill=eye)


class NematodePermafrost(LineGame):
    """Lines: 0-1 hook (~46,000 years frozen, brought back), 2 Siberian permafrost, 3 nematode in an old rodent
    burrow, 4 radiocarbon dating, 5 cryptobiosis, 6 trehalose, 7 thawed in a lab, reproduced, 100+ generations,
    8 females, new species, 9 Kolyma, 10 rotifer (~24,000 yrs), 11 take."""
    title, foe = "NEMATODE", "THE ICE"
    won = True

    def setup(self):
        self.result_frac = min(0.97, self.at(7, 0.6) / self.T)
        self.big = self.window(7, 7, 9.0)
        r = random.Random(13)
        self.specks = [(r.randint(0, LW - 1), r.randint(30, LH - 1)) for _ in range(160)]

    def frame(self, t):
        im = Image.new("RGBA", (LW, LH))
        d = ImageDraw.Draw(im)
        thaw = self._u(t, 7) if t >= self.s[min(7, len(self.s) - 1)] else 0.0
        soil = tuple(int(a + (b - a) * thaw) for a, b in zip((120, 140, 160), (100, 76, 54)))
        d.rectangle([0, 22, LW, 30], fill=(200, 220, 240) if thaw < 0.5 else (150, 190, 120))   # surface
        d.rectangle([0, 30, LW, LH], fill=soil)
        for x, y in self.specks:
            d.point((x, y), fill=(210, 230, 250) if thaw < 0.5 else (80, 60, 40))
        d.ellipse([40, 46, 120, 82], fill=tuple(c - 30 for c in soil))                       # the old burrow
        n = 1 if t < self.at(7, 0.35) else 1 + int(7 * self._u(t, 7, 8))                    # worms multiply
        for k in range(n):
            cx, cy = 56 + (k * 23) % 52, 58 + (k * 11) % 16
            wig = math.sin(t * 6 + k) * 2 if thaw > 0.3 else 0
            pts = [(cx + i * 2, cy + int(wig * math.sin(i))) for i in range(9)]
            d.line(pts, fill=(240, 180, 170) if thaw > 0.3 else (190, 200, 220), width=2)
        if t < self.s[min(7, len(self.s) - 1)]:
            yrs = int(46000 * self._u(t, 0, 4) ** 0.8)
            l2 = f"FROZEN {yrs:,} YRS".replace(",", ",")
            col = (150, 200, 255)
            r2 = ""
        else:
            gen = min(100, int(100 * self._u(t, 7, 8)))
            l2, col = f"THAWED  GEN {gen}{'+' if gen >= 100 else ''}", (240, 180, 170)
            r2 = ""
        self.hud(d, l2, col, r2)
        self.result(d, t, y=26)
        return im


class SharkSlowLife(LineGame):
    """Lines: 0 maybe older than the US, 1 North Atlantic + Arctic, 2 2016: at least 272 years, 3 biggest
    (5 m female) ~392, 4 +/- 120 years, 5-6 eye lens radiocarbon, 7 bomb carbon only in smaller sharks,
    8 grows < half an inch a year, maturity at least ~150, 9 longest-lived vertebrate known, 10 take."""
    title, foe = "GREENLAND SHARK", "TIME"
    won = True

    def setup(self):
        self.result_frac = min(0.97, self.at(9, 0.6) / self.T)
        self.big = self.window(2, 4, 10.0)
        r = random.Random(17)
        self.snow = [(r.uniform(0, LW), r.uniform(22, LH), r.uniform(0.3, 1)) for _ in range(60)]

    def frame(self, t):
        im = Image.new("RGBA", (LW, LH))
        d = ImageDraw.Draw(im)
        self.sea(d, (24, 56, 80), (4, 10, 20), floor=(30, 34, 40))
        for x0, y0, sp in self.snow:                                                         # marine snow
            d.point((int((x0 - t * 2 * sp) % LW), int(22 + (y0 + t * 3 * sp) % (LH - 22))), fill=(150, 170, 190))
        x = int(LW - ((t * 3) % (LW + 90)))                                                  # sloooow
        fish(d, x, 50, 64, (70, 80, 88), belly=(96, 104, 110), flip=True)
        d.polygon([(x + 30, 50), (x + 36, 42), (x + 40, 50)], fill=(70, 80, 88))             # dorsal fin
        if t < self.s[2]:
            l2, r2 = "AGE ?", ""
        elif t < self.s[3]:
            l2, r2 = f"AGE {int(272 * min(1, self._u(t, 2) * 1.6))}+", ""
        elif t < self.s[8]:
            l2, r2 = f"AGE {int(lerp(272, 392, self._u(t, 3) * 1.5))}", "±120" if t >= self.s[4] else ""
        else:
            l2, r2 = "GROWTH <0.5 IN/YR", ""
        self.hud(d, l2, (255, 255, 255), r2)
        if t >= self.s[8]:
            self.foot(d, "MATURE AT ~150+ YRS")
        self.result(d, t, y=26)
        return im


class BowheadLance(LineGame):
    """Lines: 0-1 2007, a 19th-century weapon fragment under the blubber, 2 bowhead near Barrow, 3 bomb lance,
    late 1800s, 4 carried it 100+ years, 5 age ~115-130, 6 may live 200+, 7 1999 eye-lens study: oldest ~211,
    8 error ~16% (177-245), 9 old stone and ivory harpoon points since 1981, 10 longest-lived mammal, 11 take."""
    title, foe = "BOWHEAD WHALE", "TIME"
    won = True

    def setup(self):
        self.result_frac = min(0.97, self.at(10, 0.6) / self.T)
        self.big = self.window(7, 8, 10.0)

    def frame(self, t):
        im = Image.new("RGBA", (LW, LH))
        d = ImageDraw.Draw(im)
        self.sea(d, (40, 90, 130), (10, 30, 60))
        for x in range(0, LW, 12):                                                           # floating ice
            d.rectangle([x + int(3 * math.sin(x)), 22, x + 8, 25], fill=(230, 240, 250))
        x = int(20 + 6 * math.sin(t * 0.3))
        fish(d, x, 44, 110, (40, 40, 46), belly=(220, 220, 225))
        d.ellipse([x + 84, 42, x + 112, 60], fill=(40, 40, 46))                              # big bow head
        d.line([(x + 90, 56), (x + 108, 52)], fill=(220, 220, 225))
        if t < self.s[min(6, len(self.s) - 1)]:                                              # the lance fragment glows
            g = 180 + int(60 * math.sin(t * 6))
            d.rectangle([x + 60, 46, x + 66, 48], fill=(g, g, 90))
        if t < self.s[3]:
            l2, r2 = "2007: FRAGMENT FOUND", ""
        elif t < self.s[5]:
            l2, r2 = "LANCE: 1800s", "100+ YRS IN"
        elif t < self.s[7]:
            l2, r2 = "AGE ~115-130", ""
        elif t < self.s[8]:
            l2, r2 = f"EYE LENS: ~{int(lerp(130, 211, self._u(t, 7) * 1.4))} YRS", ""
        else:
            l2, r2 = "~211 YRS", "177-245"
        self.hud(d, l2, (255, 255, 255), r2)
        self.result(d, t, y=26)
        return im


class LobsterMyth(LineGame):
    """Lines: 0 'immortal? not', 1 the myth, 2 keeps growing, 3 telomerase -> 'immortal', 4 molting,
    5 each molt costs more energy, 6 old lobsters can run out of energy to molt, 7 exhaustion/shell disease/
    molting trouble (predators main), 8 age hard to pin down, eyestalk rings, 9 take. The lobster doesn't score."""
    title, foe = "LOBSTER", "THE MYTH"
    won = False
    lose_text = "MYTH BUSTED: 0"

    def setup(self):
        self.result_frac = min(0.97, self.at(7, 0.7) / self.T)
        self.big = self.window(5, 7, 10.0)

    def frame(self, t):
        im = Image.new("RGBA", (LW, LH))
        d = ImageDraw.Draw(im)
        self.sea(d, (40, 90, 110), (12, 30, 40), floor=(120, 100, 70))
        molts = 0 if t < self.s[4] else 1 + int(5 * self._u(t, 4, 6))
        energy = max(0.0, 1 - sum(0.08 * (k + 1) for k in range(molts)))
        size = 22 + 3 * molts
        x, y = 70 - size // 2, 78 - size // 3
        for k in range(molts):                                                               # old shells left behind
            sx = 8 + k * 14
            d.ellipse([sx, 80, sx + 10, 84], outline=(190, 90, 60))
        tired = t >= self.s[min(6, len(self.s) - 1)]
        col = (200, 70, 50) if not tired else (150, 90, 80)
        d.ellipse([x, y, x + size, y + size // 3], fill=col)                                  # body
        d.ellipse([x + size - 4, y - 4, x + size + 8, y + 4], fill=col)                       # claws
        d.ellipse([x + size - 4, y + 6, x + size + 8, y + 14], fill=col)
        for k in range(4):
            d.line([(x + 6 + k * 4, y + size // 3), (x + 4 + k * 4, y + size // 3 + 4)], fill=col)
        if t < self.s[4]:
            l2, col2 = ("IMMORTAL?" if t >= self.s[min(3, len(self.s) - 1)] else "KEEPS GROWING"), (255, 214, 90)
        else:
            l2, col2 = f"MOLT {molts}  ENERGY {int(energy * 100)}%", ((255, 110, 90) if energy < 0.3 else (255, 255, 255))
        self.hud(d, l2, col2)
        if t >= self.s[4]:
            d.rectangle([3, LH - 9, 51, LH - 4], outline=(255, 255, 255))
            d.rectangle([4, LH - 8, 4 + int(46 * energy), LH - 5], fill=(255, 160, 90))
        self.result(d, t, y=26)
        return im


class MingShell(LineGame):
    """Lines: 0-1 longest-lived non-colonial animal: a clam, 507 years, 2 2006, ~200 quahogs dredged off Iceland,
    3 frozen on the ship (that killed them), 4 nobody knew its age until the shell was counted, 5 a line a year,
    6 first count ~405, later 507, 7 first count used a squeezed part, 8 checked with radiocarbon, 9 Ming, oldest
    non-colonial animal on record, 10 record of ocean conditions, 11 take."""
    title, foe = "MING THE CLAM", "TIME"
    won = True
    win_text = "RECORD +1"

    def setup(self):
        self.result_frac = min(0.97, self.at(9, 0.6) / self.T)
        self.big = self.window(5, 6, 10.0)

    def frame(self, t):
        im = Image.new("RGBA", (LW, LH))
        d = ImageDraw.Draw(im)
        self.sea(d, (30, 70, 100), (8, 20, 36), floor=(110, 96, 74))
        cx, cy = 80, 60
        d.pieslice([cx - 30, cy - 26, cx + 30, cy + 26], 180, 360, fill=(70, 56, 44))       # shell
        d.line([(cx - 30, cy), (cx + 30, cy)], fill=(40, 30, 24), width=2)
        counting = t >= self.s[min(5, len(self.s) - 1)]
        if t < self.s[6]:
            n = int(405 * self._u(t, 5)) if counting else 0
        else:
            n = int(lerp(405, 507, self._u(t, 6) * 1.6))
        rings = min(24, n // 21)
        for k in range(rings):                                                               # growth lines
            r = 28 - k
            d.arc([cx - r, cy - r + 2, cx + r, cy + r - 2], 200, 340, fill=(150, 126, 96))
        frozen = self.s[min(3, len(self.s) - 1)] <= t < self.s[min(4, len(self.s) - 1)]
        if frozen:
            blit(d, SUN, {"y": (200, 230, 255)}, cx - 8, cy - 20, z=2)
        if not counting:
            l2 = "AGE ?" if t >= self.s[min(2, len(self.s) - 1)] else "OFF ICELAND"
            self.hud(d, l2)
        else:
            self.hud(d, f"LINES COUNTED {n}")
            self.foot(d, "1 LINE = 1 YEAR")
        self.result(d, t, y=26)
        return im


# ---------------------------------------------------------------- round 5: torn apart / round 6: the final round
AXO = [
    "g..............g",
    "gg.pppppppppp.gg",
    ".gppppppppppppg.",
    "ppppKppppppKpppp",
    "pppppppppppppppp",
    ".pppprrrrrrpppp.",
    "..pppppppppppp..",
]
AXO_PAL = {"p": (246, 176, 190), "g": (226, 96, 130), "K": (20, 20, 20), "r": (200, 110, 130)}


class AxolotlRegrow(LineGame):
    """Lines: 0 loses a whole leg, grows it back, 1 why can't we, 2 axolotl, Mexico City lakes, 3 regrows limb/tail,
    repairs spinal cord and parts of the brain, 4 we scar, 5 blastema: a bud of cells, 6 bone, muscle, skin, nerves,
    7 spinal cord lining cells divide faster, 8 study, 9 critically endangered, 10 take."""
    title, foe = "AXOLOTL", "LOST LEG"
    won = True

    def setup(self):
        self.result_frac = min(0.97, self.at(6, 0.8) / self.T)
        self.big = self.window(5, 6, 10.0)

    def frame(self, t):
        im = Image.new("RGBA", (LW, LH))
        d = ImageDraw.Draw(im)
        self.sea(d, (60, 110, 100), (20, 50, 46), floor=(90, 80, 60))
        for x in range(6, LW, 22):                                                           # weeds
            for y in range(50, 82, 3):
                d.point((x + int(2 * math.sin(y / 4 + t)), y), fill=(60, 130, 80))
        x, y = 40 + int(4 * math.sin(t * 0.7)), 50
        # body (long), head sprite at the front
        d.rounded_rectangle([x + 16, y + 6, x + 80, y + 16], 5, fill=AXO_PAL["p"])
        d.polygon([(x + 80, y + 8), (x + 100, y + 11), (x + 80, y + 15)], fill=AXO_PAL["p"])  # tail
        blit(d, AXO, AXO_PAL, x - 14, y, z=2)
        lost = self.at(0, 0.4) <= t
        grow = 0.0 if t < self.s[min(5, len(self.s) - 1)] else self._u(t, 5, 6)
        if t < self.s[min(5, len(self.s) - 1)] and t > self.at(0, 0.8):
            grow = 0.0
        legs = [(x + 22, True), (x + 64, False), (x + 30, True), (x + 72, True)]
        for k, (lx, ok) in enumerate(legs):
            yy = y + 16 + (0 if k < 2 else 1)
            if ok or not lost:
                d.line([(lx, yy), (lx - 3, yy + 6)], fill=AXO_PAL["g"], width=2)
            elif grow > 0:                                                                   # the blastema, then a leg
                if grow < 0.4:
                    r = 1 + int(grow * 6)
                    d.ellipse([lx - r, yy, lx + r, yy + r], fill=(255, 220, 230))
                else:
                    L = int(6 * min(1, (grow - 0.4) / 0.5))
                    d.line([(lx, yy), (lx - L // 2, yy + L)], fill=AXO_PAL["g"], width=2)
            elif lost and t < self.at(0, 0.95):                                              # the lost leg drifts off
                k2 = (t - self.at(0, 0.4))
                d.line([(lx + 4 + k2 * 6, yy + 10 + k2 * 4), (lx + 1 + k2 * 6, yy + 16 + k2 * 4)], fill=AXO_PAL["g"], width=2)
        if t < self.s[min(5, len(self.s) - 1)]:
            l2 = "LEG LOST" if lost else ""
        else:
            l2 = "BLASTEMA" if grow < 0.4 else f"REGROW {int(min(1, (grow - 0.4) / 0.5) * 100)}%"
        self.hud(d, l2, (255, 214, 90))
        if t >= self.s[min(6, len(self.s) - 1)]:
            self.foot(d, "BONE MUSCLE SKIN NERVES")
        self.result(d, t, y=26)
        return im


class PlanarianPieces(LineGame):
    """Lines: 0 cut into pieces, a piece grows a whole worm, 1 even a tiny piece, 2 planarian, 3 Morgan 1898:
    1/279 of a worm became a complete worm, 4 smaller but complete: head, brain, gut, 5 neoblasts, 6 they rebuild
    it, 7 some may become any cell, 8 Nobel, 9 some reproduce by tearing in two, 10 take."""
    title, foe = "PLANARIAN", "THE KNIFE"
    won = True

    def setup(self):
        self.result_frac = min(0.97, self.at(4, 0.8) / self.T)
        self.big = self.window(3, 4, 10.0)
        r = random.Random(21)
        self.sp = [(r.uniform(-1, 1), r.uniform(-1, 1)) for _ in range(30)]

    def worm(self, d, x, y, L, col=(120, 84, 60), eyes=True):
        h = max(2, L // 6)
        d.ellipse([x, y, x + L, y + h], fill=col)
        d.polygon([(x + L - 2, y), (x + L + h, y + h // 2), (x + L - 2, y + h)], fill=col)
        if eyes and L > 10:
            d.point((x + L - 3, y + 1), fill=(255, 255, 255))
            d.point((x + L - 3, y + h - 2), fill=(255, 255, 255))

    def frame(self, t):
        im = Image.new("RGBA", (LW, LH))
        d = ImageDraw.Draw(im)
        self.sea(d, (70, 100, 80), (30, 50, 40), floor=(80, 70, 52))
        cut = t >= self.at(0, 0.3)
        if not cut:
            self.worm(d, 40, 56, 70)
        elif t < self.s[min(3, len(self.s) - 1)]:                                            # pieces regrow
            g = self._u(t, 0, 2)
            for k in range(4):
                L = int(14 + 40 * g)
                self.worm(d, 8 + k * 38, 50 + (k % 2) * 14, L, eyes=g > 0.4)
        else:                                                                                # the 1/279 piece
            g = self._u(t, 3, 4) ** 1.4
            if g < 0.05:
                d.point((80, 62), fill=(120, 84, 60))
                d.rectangle([79, 61, 81, 63], fill=(120, 84, 60))
                d.ellipse([70, 52, 90, 72], outline=(255, 214, 90))
            else:
                self.worm(d, int(80 - 25 * g), 60, int(3 + 50 * g), eyes=g > 0.5)
                if t < self.s[min(7, len(self.s) - 1)]:                                      # neoblast sparkles
                    for k, (a, b) in enumerate(self.sp[: int(30 * g)]):
                        if (int(t * 8) + k) % 3 == 0:
                            d.point((int(80 + a * 30 * g), int(62 + b * 6)), fill=(255, 255, 200))
        if t < self.s[min(3, len(self.s) - 1)]:
            l2 = "CUT!" if cut else ""
        elif t < self.s[min(5, len(self.s) - 1)]:
            l2 = "PIECE: 1/279 OF A WORM"
        else:
            l2 = "NEOBLASTS AT WORK"
        self.hud(d, l2, (255, 214, 90))
        self.result(d, t, y=26)
        return im


class JellyfishRewind(LineGame):
    """Lines: 0 turns back into a baby, grows up again, 1 how, 2 Turritopsis dohrnii, a few mm, 3 injured,
    starving or old: doesn't just die, 4 turns back into a polyp and grows up again, 5 transdifferentiation,
    6 1996 study, 7 2022 genome, 8 'biologically immortal' but can be eaten or die of disease, 9 take."""
    title, foe = "IMMORTAL JELLYFISH", "AGE"
    won = True

    def setup(self):
        self.result_frac = min(0.97, self.at(5, 0.6) / self.T)
        self.big = self.window(3, 4, 10.0)

    def medusa(self, d, x, y, k=1.0, col=(240, 150, 120)):
        r = int(12 * k)
        d.pieslice([x - r, y - r, x + r, y + r], 180, 360, fill=col)
        d.ellipse([x - 4, y - r // 2, x + 4, y], fill=(200, 60, 60))                         # red gut
        for i in range(-r, r + 1, 3):
            d.line([(x + i, y), (x + i + int(2 * math.sin(i + y)), y + int(10 * k))], fill=col)

    def polyp(self, d, x, y, h, col=(240, 170, 140)):
        d.line([(x, 82), (x, 82 - h)], fill=col, width=2)
        for a in (-3, -1, 1, 3):
            d.line([(x, 82 - h), (x + a, 82 - h - 3)], fill=col)

    def frame(self, t):
        im = Image.new("RGBA", (LW, LH))
        d = ImageDraw.Draw(im)
        self.sea(d, (20, 70, 120), (6, 20, 50), floor=(70, 70, 80))
        bob = int(3 * math.sin(t * 2))
        s3, s4, s5 = (self.s[min(i, len(self.s) - 1)] for i in (3, 4, 5))
        if t < s3:
            self.medusa(d, 80, 44 + bob)
            stage = "ADULT"
        elif t < s4:                                                                         # old/injured: shrinking
            k = 1 - 0.6 * self._u(t, 3)
            self.medusa(d, 80, int(44 + 30 * self._u(t, 3)) + bob, k, col=(200, 140, 130))
            stage = "ADULT: OLD, HURT"
        elif t < s5:                                                                         # back to a polyp, then up again
            u = self._u(t, 4)
            if u < 0.5:
                self.polyp(d, 80, 82, int(4 + 20 * u))
                stage = "BACK TO POLYP"
            else:
                self.polyp(d, 80, 82, 14)
                kk = (u - 0.5) * 2
                self.medusa(d, 80, int(64 - 24 * kk) + bob, 0.3 + 0.7 * kk)
                stage = "GROWING UP AGAIN"
        else:
            self.polyp(d, 80, 82, 14)
            self.medusa(d, 80, 54 + bob)
            stage = "ADULT AGAIN"
        self.hud(d, stage, (255, 214, 90))
        if t >= self.s[min(8, len(self.s) - 1)]:
            self.foot(d, "CAN STILL BE EATEN", (255, 150, 120))
        self.result(d, t, y=26)
        return im


GAMES = {"woodfrog": lambda T, times: FrogBlizzard(T), "groundsquirrel": SquirrelFreeze, "molerat": MoleRatNoAir, "tardigrade": TardigradeSpace,
         "nematode": NematodePermafrost, "greenlandshark": SharkSlowLife, "bowhead": BowheadLance,
         "lobster": LobsterMyth, "ming": MingShell,
         "axolotl": AxolotlRegrow, "planarian": PlanarianPieces, "jellyfish": JellyfishRewind}


def framed(logical, label="LIVE: ROUND 1", sc=SC):
    """Upscale (nearest) and wrap in the notebook look: thick ink frame, offset shadow, LIVE tab."""
    SC = sc
    OW, OH = LW * SC + 2 * PAD + 10, LH * SC + 2 * PAD + 40
    big = logical.resize((LW * SC, LH * SC), Image.NEAREST)
    out = Image.new("RGBA", (OW, OH))
    d = ImageDraw.Draw(out)
    x0, y0 = PAD, PAD + 30
    d.rectangle([x0 + 10, y0 + 12, x0 + LW * SC + 10, y0 + LH * SC + 12], fill=INK)
    out.alpha_composite(big, (x0, y0))
    d.rectangle([x0 - 4, y0 - 4, x0 + LW * SC + 3, y0 + LH * SC + 3], outline=INK, width=6)
    f = ImageFont.load_default()
    tw = int(f.getlength(label)) + 4
    tab = Image.new("RGBA", (tw, 11))
    ImageDraw.Draw(tab).text((2, 0), label, font=f, fill=(255, 255, 255))
    tab = tab.resize((tw * 3, 33), Image.NEAREST)
    d.rectangle([x0 - 4, y0 - 40, x0 + 30 + tw * 3, y0 - 4], fill=ACCENT, outline=INK, width=4)
    d.ellipse([x0 + 6, y0 - 28, x0 + 18, y0 - 16], fill=(230, 40, 40))
    out.alpha_composite(tab, (x0 + 24, y0 - 38))
    return out


def popped(img, k):
    """Pop-in / pop-out: scale from the centre with a small overshoot; k in 0..1."""
    if k >= 1:
        return img
    if k <= 0:
        return None
    u = k
    sc = 0.5 + 0.5 * u + 0.08 * math.sin(u * math.pi)
    sm = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))), Image.NEAREST)
    out = Image.new("RGBA", img.size)
    out.alpha_composite(sm, ((img.width - sm.width) // 2, (img.height - sm.height) // 2))
    return out


def paper_windows(spec_path, min_s=2.5):
    """(start, end) of the block's lines drawn on paper (no real-footage beat): the arena's free slots."""
    import block
    spec = block.load(spec_path)
    times = block.Block(spec, wide=True).times
    out = []
    for l, (a, b) in zip(spec["lines"], times):
        if not any(bt.get("scene") == "clip" for bt in l.get("beats", [])) and b - a >= min_s:
            out.append((a + 0.4, b - 0.1))
    return out


def render_overlay(path, game, seconds, windows, label):
    blank = Image.new("RGBA", (OW, OH)).tobytes()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{OW}x{OH}",
                          "-r", str(FPS), "-i", "-", "-c:v", "qtrle", path], stdin=subprocess.PIPE)
    for i in range(int(seconds * FPS)):
        t = i / FPS
        k = max([min((t - a) / 0.25, (b - t) / 0.2, 1.0) for a, b in windows] + [0.0])
        im = popped(framed(game.frame(t), label), k) if k > 0 else None
        p.stdin.write(im.tobytes() if im else blank)
    p.stdin.close()
    p.wait()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sample"])
    ap.add_argument("--block", required=True, help="block spec .json (its _16x9.mp4 is the base)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--x", type=int, default=(1920 - OW) // 2)
    ap.add_argument("--y", type=int, default=380)
    a = ap.parse_args()
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    base = os.path.splitext(a.block)[0] + "_16x9.mp4"
    seconds = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", base],
                                   capture_output=True, text=True).stdout)
    wins = paper_windows(a.block)
    print("arena windows:", ", ".join(f"{x:.1f}-{y:.1f}" for x, y in wins))
    ov = a.out + ".overlay.mov"
    render_overlay(ov, FrogBlizzard(seconds), seconds, wins, "LIVE: ROUND 1")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", base, "-i", ov, "-filter_complex",
                    f"[0:v][1:v]overlay={a.x}:{a.y}:eof_action=pass[v]", "-map", "[v]", "-map", "0:a",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "copy", a.out], check=True)
    os.remove(ov)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
