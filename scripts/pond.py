"""Turns the last year of GitHub contributions into a koi pond.

Every day with commits is a lily pad; koi swim through and eat them.
Usage: GITHUB_TOKEN=... python scripts/pond.py <username> <output.svg>
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.request

from koi import WATER, koi, lotus, n, pad, smooth

W, H, STEP, X0, Y0, CYCLE = 1280, 290, 22, 68, 98, 28
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
PADS = {1: (6, "#3d7d57"), 2: (7.5, "#55a06d"), 3: (9, "#7cc48a"), 4: (10, "#7cc48a")}
SANS = 'font-family="ui-sans-serif,-apple-system,Segoe UI,Helvetica,Arial,sans-serif"'


def fetch(user):
    query = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      totalContributions weeks{contributionDays{date weekday contributionLevel}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"u": user}}).encode(),
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "koi-pond"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        sys.exit(f"GitHub API error: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(w, d["weekday"], LEVELS[d["contributionLevel"]], d["date"])
            for w, week in enumerate(cal["weeks"]) for d in week["contributionDays"]]
    return days, cal["totalContributions"]


def render(days, total):
    # Three koi, each sweeping its own band of the week.
    swimmers = [("kohaku", 1, 0, 84), ("ogon", 3, .16, 72), ("showa", 5, .07, 84)]
    fish, tracks = "", {}
    for name, row, start, size in swimmers:
        y = Y0 + row * STEP
        pts = [(x, y + 13 * math.sin(x / 95 + row)) for x in range(-160, W + 200, 40)]
        dist = [0]
        for a, b in zip(pts, pts[1:]):
            dist.append(dist[-1] + math.dist(a, b))
        end = start + .74
        tracks[row] = (pts, dist, start, end, size)
        motion = (f'<animateMotion dur="{CYCLE}s" repeatCount="indefinite" rotate="auto" calcMode="linear" '
                  f'keyPoints="0;0;1;1" keyTimes="0;{start};{end:.2f};1" path="{smooth(pts, closed=False)}"/>')
        fish += koi(name, size, motion, beat=1.1, shadow=(4, 7))

    def eaten_at(row, x):
        """Fraction of the cycle when that lane's koi has its mouth at x."""
        pts, dist, start, end, size = tracks[row]
        x -= size * .4
        i = max(0, min(len(pts) - 2, int((x + 160) // 40)))
        d = dist[i] + (x - pts[i][0]) / 40 * (dist[i + 1] - dist[i])
        return start + (end - start) * d / dist[-1]

    pads, empty = "", ""
    months, last = "", None
    for w, wd, level, date in days:
        x, y = X0 + w * STEP, Y0 + wd * STEP
        if wd == 0 and date[5:7] != last:
            if last is not None and w < 52:
                label = dt.date.fromisoformat(date).strftime("%b")
                months += f'<text x="{x - 6}" y="{Y0 - 24}">{label}</text>'
            last = date[5:7]
        if not level:
            empty += f'<circle cx="{x}" cy="{y}" r="1.6"/>'
            continue
        lane = min((1, 3, 5), key=lambda r: abs(r - wd))
        t = eaten_at(lane, x)
        r, color = PADS[level]
        shape = pad(0, 0, r, (w * 67 + wd * 41) % 360, color, None)
        if level == 4:
            shape += lotus(0, 0, 9)
        # Pads grow back a few seconds after being eaten, so the pond always stays readable.
        back = min(t + .09, .965)
        times = f'0;{t:.4f};{t + .008:.4f};{back:.4f};{back + .03:.4f};1'
        pads += (f'<g transform="translate({x} {y})"><g>{shape}<animateTransform attributeName="transform" type="scale" '
                 f'values="1;1;0;0;1;1" keyTimes="{times}" dur="{CYCLE}s" repeatCount="indefinite"/></g>'
                 f'<circle r="0" fill="none" stroke="#cfe9e4" stroke-width="1.2" opacity="0">'
                 f'<animate attributeName="r" values="0;0;17;17" keyTimes="0;{t:.4f};{t + .045:.4f};1" dur="{CYCLE}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values="0;0;.6;0;0" keyTimes="0;{t:.4f};{t + .004:.4f};{t + .045:.4f};1" dur="{CYCLE}s" repeatCount="indefinite"/>'
                 f'</circle></g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="{total} contributions in the last year, drawn as lily pads in a koi pond">'
            f'<defs>{WATER}<clipPath id="c"><rect width="{W}" height="{H}" rx="22"/></clipPath></defs>'
            f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="url(#w)"/>'
            f'<g fill="#a9cbc6" {SANS} font-size="20">{months}</g>'
            f'<text x="62" y="42" fill="#f7efe3" {SANS} font-size="25" font-weight="600">{total} contributions in the last year</text>'
            f'<g fill="#7fb0ab" opacity=".45">{empty}</g>{pads}{fish}</g></svg>')


if __name__ == "__main__":
    user, path = sys.argv[1:3]
    svg = render(*fetch(user))
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
