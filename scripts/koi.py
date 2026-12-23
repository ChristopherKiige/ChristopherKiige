"""Draws swimming koi as animated SVG. No dependencies."""
import math

FRAMES = 10
PROFILE = [(0, .012), (.03, .042), (.1, .08), (.2, .108), (.32, .118), (.5, .1),
           (.7, .062), (.88, .03), (1, .026)]

# Patches are (position along body 0-1, position across -1..1, length, width)
VARIETIES = {
    "kohaku": dict(body="#f7efe3", fin="#f7efe3", patches=[
        ("#dc4327", [(.13, .05, .075, .62), (.38, -.25, .13, .85), (.66, .2, .09, .9)])]),
    "tancho": dict(body="#f7efe3", fin="#f7efe3", patches=[
        ("#dc4327", [(.12, 0, .06, .55)])]),
    "utsuri": dict(body="#23262b", fin="#d8b45a", patches=[
        ("#f0b63c", [(.13, .3, .07, .6), (.36, -.4, .1, .7), (.56, .45, .08, .6), (.78, -.1, .06, .9)])]),
    "showa": dict(body="#23262b", fin="#b9bdc0", patches=[
        ("#f4ece0", [(.2, .55, .1, .5), (.5, -.6, .1, .55), (.78, .3, .07, .8)]),
        ("#d8402a", [(.11, -.1, .07, .6), (.36, .1, .1, .6), (.64, .05, .07, .7)])]),
    "ogon": dict(body="#eeb244", fin="#f8d58c", patches=[
        ("#f9d582", [(.12, 0, .07, .5), (.45, 0, .26, .22)])]),
    "asagi": dict(body="#7f9fb4", fin="#e2794f", patches=[
        ("#56788f", [(.45, 0, .27, .5)]),
        ("#e2673c", [(.15, .85, .1, .3), (.15, -.85, .1, .3)]),
        ("#dfe8ea", [(.09, 0, .07, .5)])]),
}


def width(u):
    u = max(0, min(1, u))
    for (a, wa), (b, wb) in zip(PROFILE, PROFILE[1:]):
        if u <= b:
            f = (u - a) / (b - a)
            f = f * f * (3 - 2 * f) if a > .1 else f ** .8
            return wa + (wb - wa) * f
    return PROFILE[-1][1]


def n(x):
    s = f"{x:.1f}"
    return s[:-2] if s.endswith(".0") else s


def smooth(points, closed=True):
    """Catmull-Rom curve through points, as an SVG path."""
    k = len(points)
    get = (lambda i: points[i % k]) if closed else (lambda i: points[max(0, min(k - 1, i))])
    d = [f"M{n(points[0][0])} {n(points[0][1])}"]
    for i in range(k if closed else k - 1):
        a, b, c, e = get(i - 1), get(i), get(i + 1), get(i + 2)
        d.append("C" + " ".join(n(v) for v in (
            b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6,
            c[0] - (e[0] - b[0]) / 6, c[1] - (e[1] - b[1]) / 6, c[0], c[1])))
    return "".join(d) + ("Z" if closed else "")


def koi(variety, length, motion, beat=1.4, turn=0, shadow=(7, 12)):
    """A koi facing +x. `motion` is an <animateMotion>; `turn` is the turning radius."""
    v, L = VARIETIES[variety], length

    def frame(f):
        t = f / FRAMES

        def spine(u):
            s = (.45 - u) * L
            x, y = (turn * math.sin(s / turn), turn - turn * math.cos(s / turn)) if turn else (s, 0)
            return x, y + L * (.008 + .062 * u * u) * math.sin(2 * math.pi * (u * .85 - t))

        def at(u, w):
            """Point u along the body and w (in lengths) to its side."""
            (x, y), (x1, y1), (x2, y2) = spine(u), spine(u - .02), spine(u + .02)
            dx, dy = x1 - x2, y1 - y2
            h = math.hypot(dx, dy)
            return x - dy / h * w * L, y + dx / h * w * L

        us = [0, .03, .1, .2, .32, .5, .7, .88, 1]
        out = {"body": smooth([at(u, width(u)) for u in us] + [at(u, -width(u)) for u in us[::-1]])}
        out["tail"] = smooth([at(.95, .02), at(1.1, .05), at(1.3, .115), at(1.36, .1), at(1.24, .025),
                              at(1.2, 0), at(1.25, -.03), at(1.4, -.095), at(1.34, -.12), at(1.12, -.055), at(.95, -.02)])
        flap = .02 * math.sin(2 * math.pi * t)
        fins = []
        for sd in (1, -1):
            fins.append(smooth([at(.2, sd * .085), at(.24, sd * (.19 + flap)), at(.33, sd * (.255 + flap)),
                                at(.4, sd * (.235 + flap)), at(.37, sd * .16), at(.3, sd * .09)]))
            fins.append(smooth([at(.56, sd * .07), at(.63, sd * .13), at(.7, sd * .135), at(.67, sd * .055)]))
        out["fins"] = "".join(fins)
        out["dorsal"] = smooth([at(.33, 0), at(.42, .02), at(.6, .018 + flap / 2), at(.74, .006), at(.6, -.004), at(.42, -.006)])
        out["eyes"] = [at(.075, sd * .058) for sd in (1, -1)]
        for i, (_, blobs) in enumerate(v["patches"]):
            d = ""
            for j, (cu, cv, ru, rv) in enumerate(blobs):
                pts = []
                for q in range(9):
                    a = 2 * math.pi * q / 9
                    r = 1 + .2 * math.sin(3 * a + j * 2.1 + i) + .1 * math.sin(5 * a + j)
                    u = min(.97, max(.012, cu + ru * r * math.cos(a)))
                    w = max(-.97, min(.97, cv + rv * r * math.sin(a)))
                    pts.append(at(u, w * width(u)))
                d += smooth(pts)
            out[f"p{i}"] = d
        return out

    fr = [frame(f) for f in range(FRAMES)]
    fr.append(fr[0])

    def part(key, attrs):
        vals = ";".join(f[key] for f in fr)
        return (f'<path d="{fr[0][key]}" {attrs}><animate attributeName="d" dur="{beat}s" '
                f'repeatCount="indefinite" values="{vals}"/></path>')

    eyes = "".join(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(L * .011)}" fill="#14181b"/>' for x, y in fr[0]["eyes"])
    fish = (part("fins", f'fill="{v["fin"]}" fill-opacity=".62"') + part("tail", f'fill="{v["fin"]}" fill-opacity=".72"')
            + part("body", f'fill="{v["body"]}"')
            + "".join(part(f"p{i}", f'fill="{c}"') for i, (c, _) in enumerate(v["patches"]))
            + part("dorsal", f'fill="{v["fin"]}" fill-opacity=".8" stroke="#000" stroke-opacity=".12"') + eyes)
    shade = (f'<g transform="translate({shadow[0]} {shadow[1]})" opacity=".3"><g>'
             + part("body", 'fill="#02090b"') + part("tail", 'fill="#02090b"') + motion + "</g></g>")
    return shade + "<g>" + fish + motion + "</g>"


def pad(x, y, r, angle=0, fill="#2f6b4a", vein="#4a8a62"):
    """A lily pad with its notch pointing at `angle` degrees."""
    a = math.radians(13)
    d = f"M0 0L{n(r * math.cos(a))} {n(r * math.sin(a))}A{n(r)} {n(r)} 0 1 1 {n(r * math.cos(a))} {n(-r * math.sin(a))}Z"
    veins = ""
    if vein:
        veins = '<path d="' + "".join(
            f"M0 0L{n(r * .84 * math.cos(math.radians(q)))} {n(r * .84 * math.sin(math.radians(q)))}"
            for q in range(45, 316, 45)) + f'" stroke="{vein}" stroke-width="{n(max(.8, r * .025))}" fill="none"/>'
    return f'<g transform="translate({n(x)} {n(y)}) rotate({angle})"><path d="{d}" fill="{fill}"/>{veins}</g>'


def lotus(x, y, r):
    def ring(k, r, off, c):
        return "".join(f'<path d="M0 0C{n(r * .5)} {n(-r * .42)} {n(r * .85)} {n(-r * .2)} {n(r)} 0C{n(r * .85)} {n(r * .2)} '
                       f'{n(r * .5)} {n(r * .42)} 0 0Z" fill="{c}" transform="rotate({n(off + q * 360 / k)})"/>' for q in range(k))
    return (f'<g transform="translate({n(x)} {n(y)})">' + ring(8, r, 0, "#e79aa6") + ring(8, r * .78, 22, "#f3bfc4")
            + ring(6, r * .5, 10, "#fbe3e1") + f'<circle r="{n(r * .16)}" fill="#eeb244"/></g>')


def ripple(x, y, r, dur, begin=0):
    return (f'<circle cx="{n(x)}" cy="{n(y)}" r="0" fill="none" stroke="#cfe9e4" stroke-width="1.5" opacity="0">'
            f'<animate attributeName="r" values="0;{r}" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values=".5;0" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/></circle>')


WATER = ('<linearGradient id="w" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b2a30"/>'
         '<stop offset=".55" stop-color="#114048"/><stop offset="1" stop-color="#0a2429"/></linearGradient>')
