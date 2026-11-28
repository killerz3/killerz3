"""Build the animated profile SVGs in assets/ (Rosé Pine, kz3.dev type).

Run from the repo root:  python .github/readme/gen.py
Needs: fonttools + brotli. Live data (stars, last commit, last film) is fetched
when the network allows; otherwise the fallbacks below are used.
"""
import base64, io, json, os, re, textwrap, urllib.request
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "assets")
USER, LETTERBOXD = "killerz3", "killerz3"

# Rosé Pine
BASE, SURF, OVER, HL = "#191724", "#1f1d2e", "#26233a", "#403d52"
TEXT, SUBTLE, MUTED = "#e0def4", "#908caa", "#6e6a86"
LOVE, GOLD, ROSE, PINE, FOAM, IRIS = "#eb6f92", "#f6c177", "#ebbcba", "#31748f", "#9ccfd8", "#c4a7e7"

PROJECTS = [
    dict(repo="ridealong", file="ridealong.svg", accent=FOAM, motif="browser",
         line="one logged-in chrome, driven by every agent at once",
         chips=["typescript", "chrome devtools"], hook="idle workspaces cost nothing", stars=4),
    dict(repo="jevalyzer", file="jevalyzer.svg", accent=GOLD, motif="grade",
         line="grade the agent sessions already on your disk",
         chips=["typescript", "claude code", "codex"], hook="scored for cents", stars=3),
    dict(repo="claude-discord-threads", file="discord-threads.svg", accent=IRIS, motif="chat",
         line="discord as a front-end for claude code",
         chips=["typescript", "systemd"], hook="one thread, one session", stars=3),
    dict(repo="herdr-agent-titler", file="herdr-titler.svg", accent=ROSE, motif="title",
         line="auto-titles herdr tabs with your local agents",
         chips=["python", "herdr"], hook="no api keys", stars=5),
]
LIVE = dict(commit="recently", film="Tony", film_year="2026", film_stars="★★★")


# ------------------------------------------------------------------ data
def fetch(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme", **(headers or {})})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read().decode()


def ago(ts):
    d = (datetime.now(timezone.utc) - datetime.fromisoformat(ts.replace("Z", "+00:00"))).total_seconds()
    for unit, s in (("d", 86400), ("h", 3600), ("m", 60)):
        if d >= s:
            return f"{int(d // s)}{unit} ago"
    return "just now"


def live_data():
    gh = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        gh["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    try:
        for p in PROJECTS:
            p["stars"] = json.loads(fetch(f"https://api.github.com/repos/{USER}/{p['repo']}", gh))["stargazers_count"]
        repos = json.loads(fetch(f"https://api.github.com/users/{USER}/repos?sort=pushed&per_page=1", gh))
        LIVE["commit"] = ago(repos[0]["pushed_at"])
    except Exception as e:
        print("github fetch failed, using fallbacks:", e)
    try:
        rss = fetch(f"https://letterboxd.com/{LETTERBOXD}/rss/")
        m = re.search(r"<item>\s*<title>(.*?), (\d{4})(?: - ([★½]+))?</title>", rss)
        if m:
            LIVE.update(film=m.group(1), film_year=m.group(2), film_stars=m.group(3) or "")
    except Exception as e:
        print("letterboxd fetch failed, using fallbacks:", e)


# ------------------------------------------------------------------ fonts
FONTS = {k: TTFont(os.path.join(HERE, "fonts", f)) for k, f in
         (("display", "Archivo-800.woff2"), ("mono", "IBMPlexMono-400.woff2"), ("mono5", "IBMPlexMono-500.woff2"))}
FAMILY = {"display": "kzDisplay", "mono": "kzMono", "mono5": "kzMono5"}


def width(text, font, size):
    f = FONTS[font]
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    return sum(hmtx[cmap.get(ord(c), cmap[32])][0] for c in text) * size / upm


def face(font, chars):
    f = TTFont(os.path.join(HERE, "fonts", os.path.basename(FONTS[font].reader.file.name)))
    opts = Options(); opts.flavor = "woff2"; opts.layout_features = ["kern", "liga"]
    s = Subsetter(opts); s.populate(text=chars + " "); s.subset(f)
    buf = io.BytesIO(); f.flavor = "woff2"; f.save(buf)
    return (f"@font-face{{font-family:{FAMILY[font]};src:url(data:font/woff2;base64,"
            f"{base64.b64encode(buf.getvalue()).decode()}) format('woff2')}}")


def T(x, y, s, font="mono", size=12, fill=TEXT, extra=""):
    """A text node; class tells the writer which embedded font it needs."""
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{font}" font-size="{size}" fill="{fill}" {extra}>{escape(s)}</text>'


def write(name, body, w, h, css=""):
    used = {}
    for cls, txt in re.findall(r'class="(\w+)"[^>]*>(.*?)</text>', body, re.S):
        used[cls] = used.get(cls, "") + re.sub(r"<[^>]+>", "", txt).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    faces = "".join(face(k, "".join(sorted(set(v)))) for k, v in used.items() if k in FONTS)
    rules = "".join(f".{k}{{font-family:{FAMILY[k]},ui-monospace,monospace}}" for k in FONTS)
    rules = rules.replace(".display{font-family:kzDisplay,ui-monospace,monospace}",
                          ".display{font-family:kzDisplay,'Archivo','Helvetica Neue',Arial,sans-serif}")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
           f'xml:space="preserve"><style>{faces}{rules}{css}</style>\n{body}\n</svg>\n')
    with open(os.path.join(OUT, name), "w") as f:
        f.write(svg)
    print(f"{name:24} {len(svg) / 1024:5.1f} KB")


def label(x, y, s, fill=SUBTLE, anchor="start"):
    return T(x, y, s.upper(), "mono", 10.5, fill, f'letter-spacing="2.2" text-anchor="{anchor}"')


def live_dot(x, y):
    return (f'<circle cx="{x}" cy="{y}" r="3" fill="{LOVE}"><animate attributeName="opacity" values="1;.25;1" '
            f'dur="1.6s" repeatCount="indefinite"/></circle>' + label(x + 8, y + 3.5, "live", LOVE))


# ------------------------------------------------------------------ header
def header():
    W, H = 880, 260
    css = (".rise{animation:rise 1s cubic-bezier(.2,.8,.2,1) both}"
           "@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}"
           ".d1{animation-delay:.15s}.d2{animation-delay:.3s}.d3{animation-delay:.6s}.d4{animation-delay:.8s}"
           ".glow{animation:drift 14s ease-in-out infinite alternate}"
           "@keyframes drift{from{transform:translate(0,0)}to{transform:translate(160px,40px)}}")
    p = [f'<defs><radialGradient id="rg"><stop offset="0" stop-color="{PINE}" stop-opacity=".35"/>'
         f'<stop offset="1" stop-color="{PINE}" stop-opacity="0"/></radialGradient>'
         f'<clipPath id="card"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs>',
         f'<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="{BASE}"/>'
         f'<circle class="glow" cx="220" cy="90" r="260" fill="url(#rg)"/></g>']
    # left panel
    p.append(f'<rect x="12.5" y="12.5" width="574" height="235" rx="12" fill="{SURF}" fill-opacity=".7" stroke="{HL}"/>')
    p.append(f'<g class="rise">{T(38, 48, "~ india", "mono", 12, FOAM)}</g>')
    p.append(f'<g class="rise d1">{T(36, 104, "shubhveer", "display", 50, TEXT, "letter-spacing=\"-1.5\"")}</g>')
    p.append(f'<g class="rise d2"><text x="36" y="154" class="display" font-size="50" fill="{TEXT}" '
             f'letter-spacing="-1.5">singh chaudhary<tspan fill="{GOLD}">.</tspan></text></g>')
    # rotating subtitle, typed then erased
    phrases = ["backend engineer @ magicpin", "building tools for ai coding agents",
               "first author, springer paper", "terminally on letterboxd"]
    FS, CW, CYC, SP = 14, 14 * 0.6, 16.0, 0.05
    slot = CYC / len(phrases)
    for i, s in enumerate(phrases):
        n, t0 = len(s), i * slot
        vals, keys = ["0", "0"], ["0", f"{t0 / CYC:.4f}"]
        for k in range(1, n + 1):
            vals.append(f"{k * CW:.1f}"); keys.append(f"{(t0 + 0.2 + k * SP) / CYC:.4f}")
        t_erase = t0 + slot - 0.5
        for k in range(n - 1, -1, -1):  # fast erase
            vals.append(f"{k * CW:.1f}"); keys.append(f"{(t_erase + (n - k) * 0.012) / CYC:.4f}")
        vals.append("0"); keys.append("1")
        p.append(f'<clipPath id="s{i}"><rect x="38" y="186" height="24" width="0"><animate attributeName="width" '
                 f'dur="{CYC}s" repeatCount="indefinite" calcMode="discrete" values="{";".join(vals)}" '
                 f'keyTimes="{";".join(keys)}"/></rect></clipPath>')
        p.append(f'<g clip-path="url(#s{i})">{T(38, 203, s, "mono", FS, SUBTLE, f"textLength=\"{n * CW:.1f}\" lengthAdjust=\"spacingAndGlyphs\"")}</g>')
    p.append(f'<g class="rise d3">{T(38, 228, "ai tooling · backends · self-hosted everything", "mono", 11, MUTED)}</g>')
    # right panels: now playing
    for j, (lab, big, small, link) in enumerate([
            ("last commit", LIVE["commit"], f"github/{USER}", ""),
            ("last film", LIVE["film"], f"{LIVE['film_year']}  {LIVE['film_stars']}", "")]):
        y0 = 12.5 + j * 122
        p.append(f'<g class="rise d{3 + j}"><rect x="598.5" y="{y0}" width="269" height="113" rx="12" '
                 f'fill="{SURF}" fill-opacity=".7" stroke="{HL}"/>')
        p.append(label(618, y0 + 28, lab))
        p.append(live_dot(812, y0 + 24.5))
        big_size = 28 if width(big, "mono5", 28) < 230 else 20
        p.append(T(618, y0 + 70, big, "mono5", big_size, TEXT))
        p.append(T(618, y0 + 94, small, "mono", 11.5, GOLD if j else SUBTLE) + "</g>")
    write("header.svg", "\n".join(p), W, H, css)


# ------------------------------------------------------------------ cards
CWD, CHT = 430, 214


def motif(kind, a):
    if kind == "browser":
        s = [f'<rect width="104" height="80" rx="7" fill="{BASE}" stroke="{HL}"/>']
        for i in range(3):
            s.append(f'<rect x="{7 + i * 32}" y="7" width="27" height="9" rx="3" fill="{OVER}">'
                     f'<animate attributeName="fill" dur="3s" repeatCount="indefinite" calcMode="discrete" '
                     f'values="{";".join(a if j == i else OVER for j in range(3))}" keyTimes="0;.333;.666"/></rect>')
        for i in range(3):
            s.append(f'<rect x="10" y="{28 + i * 13}" width="{76 - i * 20}" height="5" rx="2" fill="{OVER}"/>')
        s.append(f'<path d="M0 0L0 11L3 8L6 13L8 12L5 7L9 7Z" fill="{TEXT}"><animateTransform attributeName="transform" '
                 f'type="translate" dur="3s" repeatCount="indefinite" values="18,14;50,14;82,14;18,14" '
                 f'keyTimes="0;.333;.666;1" calcMode="spline" keySplines=".4 0 .2 1;.4 0 .2 1;.4 0 .2 1"/></path>')
        return "".join(s)
    if kind == "grade":
        s = []
        for i, (w, c, g) in enumerate([(92, a, "A"), (64, IRIS, "B"), (78, FOAM, "A-")]):
            y = 8 + i * 26
            s.append(f'<rect y="{y}" width="104" height="10" rx="5" fill="{OVER}"/>')
            s.append(f'<rect y="{y}" width="0" height="10" rx="5" fill="{c}"><animate attributeName="width" '
                     f'values="0;{w};{w};0" keyTimes="0;.35;.9;1" dur="4s" begin="{i * .25}s" repeatCount="indefinite" '
                     f'calcMode="spline" keySplines=".2 .8 .2 1;0 0 1 1;.4 0 1 1"/></rect>')
        return "".join(s)
    if kind == "chat":
        s = []
        for i, (x, w, c) in enumerate([(0, 64, OVER), (34, 70, a), (0, 52, OVER)]):
            k0 = .1 + i * .22
            s.append(f'<rect x="{x}" y="{4 + i * 26}" width="{w}" height="17" rx="8.5" fill="{c}" opacity="0">'
                     f'<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{k0:.2f};{k0 + .08:.2f};.9;1" '
                     f'dur="4.5s" repeatCount="indefinite"/></rect>')
        return "".join(s)
    word, n = "fix-auth", 8
    cw = 11 * 0.6
    kt = ";".join(f"{.1 + i * .6 / n:.3f}" for i in range(n + 1))
    vals = ";".join(f"{i * cw:.1f}" for i in range(n + 1))
    return (f'<rect width="104" height="28" rx="7" fill="{BASE}" stroke="{HL}"/>'
            f'<rect x="8" y="10" width="8" height="8" rx="2" fill="{a}"/>'
            f'<clipPath id="tc"><rect x="21" y="4" height="20" width="0"><animate attributeName="width" dur="3.5s" '
            f'repeatCount="indefinite" calcMode="discrete" values="0;{vals};0" keyTimes="0;{kt};.95"/></rect></clipPath>'
            f'<g clip-path="url(#tc)">{T(21, 18.5, word, "mono", 11, TEXT, f"textLength=\"{n * cw:.1f}\" lengthAdjust=\"spacingAndGlyphs\"")}</g>'
            f'<rect y="38" width="104" height="28" rx="7" fill="{BASE}" stroke="{HL}" opacity=".5"/>'
            f'<rect x="8" y="48" width="8" height="8" rx="2" fill="{OVER}"/>')


def card(i, pj):
    a = pj["accent"]
    p = [f'<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{a}" stop-opacity="0"/>'
         f'<stop offset=".5" stop-color="{a}"/><stop offset="1" stop-color="{a}" stop-opacity="0"/></linearGradient>'
         f'<clipPath id="cc"><rect width="{CWD}" height="{CHT}" rx="14"/></clipPath></defs>',
         f'<rect x=".5" y=".5" width="{CWD - 1}" height="{CHT - 1}" rx="14" fill="{SURF}" stroke="{HL}"/>',
         f'<g clip-path="url(#cc)"><rect x="-180" y="0" width="180" height="2" fill="url(#g)">'
         f'<animate attributeName="x" values="-180;{CWD}" dur="5s" begin="{i * .7}s" repeatCount="indefinite"/></rect></g>',
         label(24, 36, f"side quest · 0{i + 1}"),
         T(CWD - 24, 36, f"★ {pj['stars']}", "mono", 11.5, GOLD, 'text-anchor="end"')]
    size = 26
    while width(pj["repo"], "display", size) > 270:
        size -= 1
    p.append(T(24, 76, pj["repo"], "display", size, TEXT, 'letter-spacing="-.5"'))
    for k, ln in enumerate(textwrap.wrap(pj["line"], 36)[:2]):
        p.append(T(24, 102 + k * 18, ln, "mono", 12, SUBTLE))
    x = 24
    for c in pj["chips"]:
        w = len(c) * 10.5 * 0.6 + 18
        p.append(f'<rect x="{x}" y="141" width="{w:.1f}" height="20" rx="10" fill="none" stroke="{HL}"/>')
        p.append(T(x + 9, 154.5, c, "mono", 10.5, SUBTLE))
        x += w + 6
    p.append(T(24, 190, pj["hook"], "mono", 11.5, GOLD))
    p.append(T(CWD - 24, 190, "watch it live →", "mono", 11, a, 'text-anchor="end"'))
    p.append(f'<g transform="translate({CWD - 128},56)">{motif(pj["motif"], a)}</g>')
    write(pj["file"], "\n".join(p), CWD, CHT)


# ------------------------------------------------------------------ ticker
def ticker():
    W, H, FS = 880, 44, 11.5
    items = [("the full reel:", "kz3.dev"), ("last film:", f"{LIVE['film']} {LIVE['film_stars']}"),
             ("last commit:", LIVE["commit"]), ("now building:", "tools for ai agents"),
             ("shot on location in", "india"), ("post-credits:", "let's talk")]
    parts, x = [], 0.0
    cw = FS * 0.6
    for a, b in items:
        parts.append(T(x, 0, a, "mono", FS, MUTED)); x += (len(a) + 1) * cw
        parts.append(T(x, 0, b, "mono5", FS, TEXT)); x += len(b) * cw + 18
        parts.append(f'<circle cx="{x:.1f}" cy="-4" r="2.5" fill="{GOLD}"/>'); x += 18
    run = "".join(parts)
    body = (f'<defs><clipPath id="tk"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="11"/></clipPath>'
            f'<linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="{SURF}"/><stop offset=".06" '
            f'stop-color="{SURF}" stop-opacity="0"/><stop offset=".94" stop-color="{SURF}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{SURF}"/></linearGradient></defs>'
            f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{SURF}" stroke="{HL}"/>'
            f'<g clip-path="url(#tk)"><g transform="translate(0,26.5)"><g>{run}<g transform="translate({x:.1f},0)">{run}</g>'
            f'<animateTransform attributeName="transform" type="translate" from="0 0" to="{-x:.1f} 0" '
            f'dur="{x / 40:.1f}s" repeatCount="indefinite"/></g></g>'
            f'<rect width="{W}" height="{H}" fill="url(#fade)"/></g>')
    write("ticker.svg", body, W, H)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    live_data()
    header()
    for i, pj in enumerate(PROJECTS):
        card(i, pj)
    ticker()
