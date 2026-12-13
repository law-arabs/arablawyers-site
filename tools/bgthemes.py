# Topic backgrounds for capsule cards: generated vector scenes (no third-party imagery).
# Usage: from bgthemes import bg_svg ; bg_svg("fire", w, h) -> <svg ...> placed behind the card content.
import random

GOLD = "#C9A24D"

def _glow(color, cx, cy, r, op):
    return (f'<radialGradient id="g" cx="{cx}" cy="{cy}" r="{r}"><stop offset="0" stop-color="{color}" stop-opacity="{op}"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>')

def _fire(w, h):
    rnd = random.Random(7)
    defs = ('<linearGradient id="fl" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#ff3d00"/>'
            '<stop offset=".45" stop-color="#ff8a00"/><stop offset="1" stop-color="#ffd54a" stop-opacity="0"/></linearGradient>'
            + _glow("#ff5a1f", ".5", "1", ".75", ".55"))
    body = f'<rect width="{w}" height="{h}" fill="url(#g)"/>'
    n = 14
    for i in range(n):
        x = w * (i + .5) / n + rnd.uniform(-30, 30)
        fh = h * rnd.uniform(.28, .55); fw = w / n * rnd.uniform(1.3, 2.1)
        b = h + 10
        s = rnd.choice([-1, 1])
        for k, (sc, op) in enumerate([(1, rnd.uniform(.35, .55)), (.55, .55)]):
            hh, ww = fh * sc, fw * sc
            body += (f'<path d="M{x-ww/2:.0f} {b} C{x-ww*.7:.0f} {b-hh*.45:.0f} {x-ww*.05:.0f} {b-hh*.5:.0f} {x-ww*.2*s:.0f} {b-hh*.75:.0f} '
                     f'C{x-ww*.3*s:.0f} {b-hh*.9:.0f} {x+ww*.1*s:.0f} {b-hh*.95:.0f} {x+ww*.25*s:.0f} {b-hh:.0f} '
                     f'C{x+ww*.15*s:.0f} {b-hh*.8:.0f} {x+ww*.75:.0f} {b-hh*.55:.0f} {x+ww/2:.0f} {b} Z" fill="{'url(#fl)' if k==0 else '#ffd27a'}" opacity="{op:.2f}"/>')
    for _ in range(60):
        body += f'<circle cx="{rnd.uniform(0,w):.0f}" cy="{rnd.uniform(h*.35,h):.0f}" r="{rnd.uniform(1.5,4):.1f}" fill="#ffb347" opacity="{rnd.uniform(.2,.7):.2f}"/>'
    return defs, body

def _icons(paths, color, w, h, big_scale, glowc):
    rnd = random.Random(3)
    defs = _glow(glowc, ".5", ".35", ".7", ".35")
    body = f'<rect width="{w}" height="{h}" fill="url(#g)"/>'
    # faint pattern
    step = 180
    k = 0
    for yy in range(60, h, step):
        for xx in range(40 + (yy // step % 2) * 90, w, step):
            p = paths[k % len(paths)]; k += 1
            body += (f'<g transform="translate({xx} {yy}) rotate({rnd.uniform(-15,15):.0f}) scale(.42)" '
                     f'stroke="{color}" stroke-width="6" fill="none" stroke-linecap="round" stroke-linejoin="round" opacity=".10">{p}</g>')
    # big hero illustration, bottom-left, behind text
    body += (f'<g transform="translate({w*.52:.0f} {h*.40:.0f}) scale({big_scale})" stroke="{color}" stroke-width="5" fill="none" '
             f'stroke-linecap="round" stroke-linejoin="round" opacity=".14">{paths[0]}</g>')
    return defs, body

P = {
 "cart": '<path d="M10 30 H45 L70 140 H170 L190 60 H55"/><circle cx="85" cy="170" r="14"/><circle cx="155" cy="170" r="14"/>',
 "bag": '<path d="M40 60 H160 L175 190 H25 Z"/><path d="M70 60 V45 Q100 5 130 45 V60"/>',
 "box": '<path d="M30 70 L100 35 L170 70 L170 160 L100 195 L30 160 Z"/><path d="M30 70 L100 105 L170 70 M100 105 V195"/>',
 "tag": '<path d="M20 100 L100 20 H180 V100 L100 180 Z"/><circle cx="145" cy="55" r="12"/>',
 "brief": '<rect x="20" y="60" width="160" height="110" rx="14"/><path d="M72 60 V40 Q72 30 82 30 H118 Q128 30 128 40 V60 M20 105 H180"/>',
 "gear": '<circle cx="100" cy="100" r="35"/><path d="M100 20 V45 M100 155 V180 M20 100 H45 M155 100 H180 M43 43 L61 61 M139 139 L157 157 M157 43 L139 61 M61 139 L43 157"/>',
 "helmet": '<path d="M30 140 Q30 50 100 45 Q170 50 170 140 Z M15 140 H185 M100 45 V95"/>',
 "build": '<rect x="30" y="40" width="70" height="150"/><rect x="110" y="90" width="60" height="100"/><path d="M45 60 H85 M45 85 H85 M45 110 H85 M45 135 H85 M125 110 H155 M125 135 H155 M125 160 H155"/>',
 "house": '<path d="M25 100 L100 35 L175 100 M45 85 V185 H155 V85"/><rect x="85" y="130" width="30" height="55"/>',
 "key": '<circle cx="60" cy="100" r="35"/><path d="M95 100 H180 M150 100 V130 M170 100 V125"/>',
 "car": '<path d="M20 140 V115 L45 75 H150 L180 115 V140 Z M45 75 L60 115 H140 L150 75"/><circle cx="60" cy="145" r="18"/><circle cx="145" cy="145" r="18"/>',
 "light": '<rect x="70" y="20" width="60" height="150" rx="20"/><circle cx="100" cy="55" r="15"/><circle cx="100" cy="95" r="15"/><circle cx="100" cy="135" r="15"/>',
 "coin": '<ellipse cx="100" cy="60" rx="70" ry="22"/><path d="M30 60 V140 Q100 175 170 140 V60 M30 100 Q100 135 170 100"/>',
 "chart": '<path d="M25 175 H180 M25 175 V25 M40 150 L80 110 L110 130 L170 50 M145 50 H170 V75"/>',
 "lock": '<rect x="45" y="85" width="110" height="95" rx="12"/><path d="M70 85 V60 Q100 20 130 60 V85"/><circle cx="100" cy="130" r="12"/>',
 "chip": '<rect x="55" y="55" width="90" height="90" rx="10"/><path d="M75 55 V25 M100 55 V25 M125 55 V25 M75 145 V175 M100 145 V175 M125 145 V175 M55 75 H25 M55 100 H25 M55 125 H25 M145 75 H175 M145 100 H175 M145 125 H175"/>',
 "at": '<circle cx="100" cy="100" r="30"/><path d="M130 100 V115 Q130 140 155 130 Q180 115 175 90 Q165 30 100 30 Q30 30 30 100 Q30 170 100 170 Q130 170 150 155"/>',
 "court": '<path d="M20 70 L100 25 L180 70 Z M30 180 H170 M40 165 H160 M50 80 V160 M80 80 V160 M120 80 V160 M150 80 V160"/>',
 "scales": '<path d="M100 25 V170 M35 55 H165 M35 55 L12 115 H58 Z M165 55 L142 115 H188 Z M65 172 H135"/>',
 "people": '<circle cx="70" cy="60" r="22"/><circle cx="135" cy="70" r="18"/><path d="M30 170 Q30 100 70 100 Q110 100 110 170 M105 170 Q105 110 135 110 Q170 110 170 170"/>',
 "heart": '<path d="M100 170 L35 105 Q10 75 35 50 Q65 25 100 60 Q135 25 165 50 Q190 75 165 105 Z"/>',
 "pulse": '<path d="M10 100 H60 L75 60 L95 145 L115 40 L130 100 H190"/>',
 "cross": '<path d="M75 25 H125 V75 H175 V125 H125 V175 H75 V125 H25 V75 H75 Z"/>',
 "plane": '<path d="M100 20 Q112 20 112 45 V85 L185 120 V138 L112 118 V160 L135 175 V188 L100 180 L65 188 V175 L88 160 V118 L15 138 V120 L88 85 V45 Q88 20 100 20 Z"/>',
 "doc": '<path d="M40 15 H125 L160 50 V185 H40 Z M125 15 V50 H160 M65 80 H135 M65 108 H135 M65 136 H110"/>',
}

THEMES = {
 "consumer": (["cart", "bag", "box", "tag"], "#5fd3c6", "#1aa39a"),
 "work":     (["brief", "gear", "helmet", "doc"], GOLD, "#d08b2c"),
 "realestate": (["build", "house", "key", "doc"], "#9fc4ff", "#3a78d8"),
 "traffic":  (["car", "light", "doc"], "#ffcc4d", "#e0a400"),
 "money":    (["coin", "chart", "doc"], "#7ee08a", "#2fa84a"),
 "cyber":    (["lock", "chip", "at"], "#59d0ff", "#1d8fd0"),
 "court":    (["court", "scales", "doc"], GOLD, "#b88a2a"),
 "family":   (["people", "house", "heart"], "#ff9fb8", "#d05078"),
 "health":   (["cross", "pulse", "heart"], "#ff7b7b", "#d03a3a"),
 "cooperative": (["people", "coin", "build", "chart"], "#8fe3b0", "#2f9e64"),
 "travel":   (["plane", "doc"], "#a3e4ff", "#2f9ad8"),
}

def bg_svg(theme, w=1080, h=1350):
    if not theme:
        return ""
    if theme == "fire":
        defs, body = _fire(w, h)
    else:
        paths, col, glow = THEMES[theme]
        defs, body = _icons([P[p] for p in paths], col, w, h, 2.6, glow)
    # dark veil keeps text legible
    veil = (f'<linearGradient id="vb" x1="0" y1="0" x2="0" y2="1"><stop offset=".62" stop-color="#0B1B33" stop-opacity="0"/>'
            f'<stop offset=".8" stop-color="#0B1B33" stop-opacity=".72"/><stop offset="1" stop-color="#0B1B33" stop-opacity=".85"/></linearGradient>'
            f'<rect width="{w}" height="{h}" fill="#0B1B33" opacity=".15"/><rect width="{w}" height="{h}" fill="url(#vb)"/>')
    return (f'<svg class="bgart" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">'
            f'<defs>{defs}</defs>{body}{veil}</svg>')
