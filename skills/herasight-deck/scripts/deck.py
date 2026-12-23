#!/usr/bin/env python3
"""Herasight deck builder.

  deck.py build  SPEC.json --out ROOT [--assets assets.json]   spec -> ROOT/project/{deck.json,deck.css,slides/*.html}
  deck.py check  SPEC.json [--assets assets.json]              copy and rule checks only (no files written)
  deck.py new    RECIPE --out SPEC.json [--clinic NAME]        starter spec from a recipe
  deck.py list                                                 recipes, modules and slide types

A spec is JSON: {"title": ..., "footer": ..., "slides": [ {"type": ...}, {"use": "pgtm"}, ... ]}.
See references/slide-types.md for every field. Standard library only.
"""
import argparse, copy, datetime, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
CSS = os.path.join(SKILL, "assets", "herasight-deck.css")
MODULES = os.path.join(SKILL, "assets", "modules")
RECIPES = os.path.join(SKILL, "assets", "recipes.json")
BRAND = os.path.join(SKILL, "assets", "brand")

LEGAL = ("Herasight is CAP/CLIA certified. Not FDA-cleared. Not medical advice or a diagnosis. "
         "Screening reduces but does not eliminate risk.")
FACES = {
    "eb-garamond": {"family": "EB Garamond", "href": "https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,500;1,400&display=swap"},
    "google-sans-flex": {"family": "Google Sans Flex", "href": "https://fonts.googleapis.com/css2?family=Google+Sans+Flex:wght@300..700&display=swap"},
}
ICONS = set("Activity Book Chart Chat Check CheckCircle Clock Cloud Code Database Globe GraduationCap Home Key "
            "Lightbulb Lightning Link Lock PaperPlane Play Search Settings Star ThumbsUp Tool Trust Users Verified "
            "Warning Wrench".split())
DEFAULT_CONTACTS = [
    ["Onboarding and results", "client@herasight.com"],
    ["Kits, shipping and samples", "lab@herasight.com · +1-984-209-5783"],
    ["PGT-M case review", "gc@herasight.com"],
    ["Website", "www.herasight.com"],
]
NBSP = "\u00a0"

# ------------------------------------------------------------------ text

UNITS = r"(weeks?|days?|hours?|months?|years?|Mb|kb|cells?|genes?|embryos?|diseases?|steps?|tests?|cycles?|slides?|minutes?|x|×)"


def _typo(s):
    s = re.sub(r"(\w)'(\w)", "\\1\u2019\\2", s)
    s = re.sub(r'"([^"]*)"', "\u201c\\1\u201d", s)
    s = s.replace("'", "\u2019")
    return s


def T(s, bind=True):
    """Slide text: escape, *italic*, **bold**, newline = line break, keep numbers with units, no orphans."""
    if s is None:
        return ""
    s = _typo(str(s))
    out = []
    for line in s.split("\n"):
        line = line.strip()
        if bind:
            line = re.sub(r"(\d) (to) (\d)", "\\1 \\2" + NBSP + "\\3", line)
            line = re.sub(r"(\d[\d,.]*[%x×+]?) " + UNITS + r"\b", "\\1" + NBSP + "\\2", line)
            words = line.split(" ")
            if len(words) >= 4 and len(words[-1]) <= 12 and NBSP not in words[-1]:
                line = " ".join(words[:-1]) + NBSP + words[-1]
        line = html.escape(line, quote=False)
        line = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line)
        line = re.sub(r"\*(.+?)\*", r"<i>\1</i>", line)
        out.append(line)
    return "<br>".join(out)


def balance(s, per_line):
    """Break a headline into even lines (no orphan last word). Manual line breaks win."""
    s = str(s or "")
    if "\n" in s or len(plain(s)) <= per_line:
        return s
    words = s.split(" ")
    L = [len(plain(w)) for w in words]
    n = len(words)
    k = -(-(sum(L) + n - 1) // per_line)
    best = (None, None)

    def go(i, left, cuts, cost, widest):
        nonlocal best
        if left == 1:
            w = sum(L[i:]) + (n - i - 1)
            if w > per_line + 3:
                return
            ws = widest + [w]
            c = max(ws) - min(ws) + (8 if n - i == 1 else 0)
            if best[0] is None or c < best[0]:
                best = (c, cuts)
            return
        w = -1
        for j in range(i, n - left + 1):
            w += L[j] + 1
            if w > per_line + 3:
                break
            go(j + 1, left - 1, cuts + [j], cost, widest + [w])

    for kk in (k, k + 1):
        go(0, kk, [], 0, [])
        if best[1] is not None:
            break
    if best[1] is None:
        return s
    out = []
    for i, w in enumerate(words):
        out.append(w)
        out.append("\n" if i in best[1] else " ")
    out = "".join(out[:-1])
    # keep *italic* spans intact across a break
    fixed, open_i = [], False
    for line in out.split("\n"):
        stars = len(re.findall(r"(?<!\*)\*(?!\*)", line))
        if open_i:
            line = "*" + line
        open_i = (stars + (1 if open_i else 0)) % 2 == 1
        if open_i:
            line += "*"
        fixed.append(line)
    return "\n".join(fixed)


def N(s):
    """Speaker notes: plain text."""
    return html.escape(_typo(str(s or "")).replace("\n", " "), quote=False)


def plain(s):
    return re.sub(r"\s+", " ", re.sub(r"[*]", "", str(s or "").replace("\n", " "))).strip()


def slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", plain(s).lower()).strip("-")
    return (s[:26].strip("-") or "slide")


def anim(i, on=True):
    return f' class="rise" style="--i:{i}"' if on else ""


def cls(base, i=None, reveal=False, extra=""):
    c = base
    if reveal:
        c += " fragment"
    elif i is not None:
        c += " rise"
    if extra:
        c += " " + extra
    st = f' style="--i:{i}"' if (i is not None and not reveal) else ""
    return f' class="{c}"{st}'


# ------------------------------------------------------------------ shared pieces

MOTIF = (
    '<svg class="motif fadein" style="--i:1" width="920" height="1080" viewBox="0 0 920 1080" fill="none" data-alt="decorative">'
    + "".join(
        f'<circle cx="640" cy="540" r="{r}" stroke="#B8D1ED" stroke-opacity="{o}" stroke-width="1.5"/>'
        for r, o in [(120, .30), (210, .24), (300, .20), (390, .16), (480, .13), (570, .10), (660, .08), (750, .06)]
    )
    + '<path d="M640 240 A300 300 0 0 1 940 540" stroke="#B8D1ED" stroke-opacity=".75" stroke-width="3"/>'
    + '<path d="M250 540 A390 390 0 0 0 640 930" stroke="#3F6FA8" stroke-opacity=".9" stroke-width="3"/>'
    + '<circle cx="640" cy="540" r="34" fill="#3F6FA8"/><circle cx="640" cy="540" r="12" fill="#B8D1ED"/>'
    + '<circle cx="852" cy="328" r="9" fill="#B8D1ED"/><circle cx="364" cy="816" r="9" fill="#3F6FA8"/>'
    + '<circle cx="640" cy="330" r="6" fill="#B8D1ED" fill-opacity=".7"/><circle cx="1030" cy="540" r="6" fill="#B8D1ED" fill-opacity=".5"/>'
    + '<circle cx="436" cy="336" r="5" fill="#B8D1ED" fill-opacity=".5"/><circle cx="160" cy="540" r="6" fill="#B8D1ED" fill-opacity=".4"/>'
    + "</svg>"
)
CHECK_SVG = ('<svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="3" '
             'stroke-linecap="round" stroke-linejoin="round" data-alt="decorative"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>')


def art(kind):
    if kind == "dots":
        on = {7, 12, 17, 38, 42}
        c = "".join(
            f'<circle cx="{20 + 34 * (i % 8)}" cy="{20 + 34 * (i // 8)}" r="11" fill="{"#3F6FA8" if i in on else "#C9D0D4"}"/>'
            for i in range(48))
        return f'<svg width="280" height="210" viewBox="0 0 280 210" aria-label="A grid of genes with a few highlighted">{c}</svg>'
    if kind == "weights":
        return ('<svg width="280" height="210" viewBox="0 0 280 210" aria-label="Bars of different heights, one per variant">'
                '<line x1="6" y1="180" x2="274" y2="180" stroke="#566475" stroke-width="2"/>'
                '<rect x="16" y="30" width="34" height="150" fill="#202B38"/><rect x="68" y="120" width="34" height="60" fill="#3F6FA8"/>'
                '<rect x="120" y="70" width="34" height="110" fill="#202B38"/><rect x="172" y="145" width="34" height="35" fill="#B8D1ED"/>'
                '<rect x="224" y="95" width="34" height="85" fill="#3F6FA8"/></svg>')
    if kind == "scale":
        return ('<svg width="300" height="120" viewBox="0 0 300 120" aria-label="A single score on a scale from low to high">'
                '<defs><linearGradient id="nrg" x1="0" x2="1"><stop offset="0" stop-color="#B8D1ED"/>'
                '<stop offset="0.5" stop-color="#6C7E92"/><stop offset="1" stop-color="#202B38"/></linearGradient></defs>'
                '<rect x="10" y="60" width="280" height="30" rx="15" fill="url(#nrg)"/>'
                '<path d="M196 28 L212 28 L204 50 Z" fill="#202B38"/></svg>')
    return ""


class Ctx:
    def __init__(self, spec, assets):
        self.spec = spec
        self.assets = assets or {}
        self.warn = []
        self.needed = {}

    def asset(self, key):
        v = self.assets.get(key)
        if isinstance(v, dict):
            v = v.get("url")
        self.needed[key] = v or ""
        if not v:
            v = "/_blob/" + re.sub(r"[^A-Za-z0-9]", "", key.upper())
        return v


def header(c, s):
    eb = T(s.get("eyebrow") or s.get("_section_eyebrow") or c.spec.get("footer", "Herasight"), bind=False)
    return ('<div class="hd">\n<div class="hdrow">\n<div class="headtext">\n'
            f'<p class="eyebrow">{eb}</p>\n<h2>{T(s.get("title"), bind=False)}</h2>\n</div>\n'
            f'<img class="logo" src="{c.asset("logo_navy")}" alt="Herasight">\n</div>\n'
            '<div class="rule"><div class="rule-a"></div><div class="rule-b"></div></div>\n</div>')


def footer(c, s):
    left = s.get("foot") or s.get("source") or s.get("_footer") or c.spec.get("footer", "Herasight")
    pg = s.get("_n", "")
    return (f'<div class="ft"><div class="ftrule"></div><div class="ftrow"><p>{T(left, bind=False)}</p>'
            f'<p class="pg">{pg}</p></div></div>')


def wrap(c, s, body, klass="", top=False):
    b = "body top" if top else "body"
    inner = f'{header(c, s)}\n<div class="{b}">\n{body}\n</div>\n{footer(c, s)}'
    return klass, "", inner


def callout(d, i=None):
    if not d:
        return ""
    if isinstance(d, str):
        d = {"text": d}
    lab = f'<p class="eyebrow">{T(d["label"], bind=False)}</p>' if d.get("label") else ""
    return f'<div{cls("callout", i)}><div class="callbar"></div>{lab}<p class="ctext">{T(d.get("text"))}</p></div>'


def sidecard(d, i=None):
    if not d:
        return ""
    k = "sidecard navy" if d.get("navy") else "sidecard"
    out = [f'<div{cls(k, i)}>']
    if d.get("eyebrow"):
        out.append(f'<p class="eyebrow">{T(d["eyebrow"], bind=False)}</p>')
    if d.get("lead"):
        out.append(f'<p class="sidetext">{T(d["lead"])}</p>')
    if d.get("big"):
        out.append(f'<p class="sidebig">{T(d["big"], bind=False)}</p>')
    if d.get("h"):
        out.append(f'<h3>{T(d["h"])}</h3>')
    if d.get("text"):
        out.append(f'<p class="sidetext">{T(d["text"])}</p>')
    for l in d.get("lines", []):
        out.append(f'<p class="sidetext">{T(l)}</p>')
    if d.get("note"):
        out.append(f'<p class="sidenote">{T(d["note"])}</p>')
    out.append("</div>")
    return "\n".join(out)


# ------------------------------------------------------------------ slide types

def t_cover(c, s):
    chips = "".join(f'<p class="chip">{T(x, bind=False)}</p>' for x in s.get("chips", []))
    right = f'<div class="chips">{chips}</div>' if chips else ""
    if s.get("clinic"):
        when = f' · {T(s["date"], bind=False)}' if s.get("date") else ""
        right = f'<p>Prepared for {T(s["clinic"], bind=False)}{when}</p>'
    elif s.get("date"):
        right = f'<p>{T(s["date"], bind=False)}</p>'
    lead = f'<p class="lead">{T(s["lead"])}</p>' if s.get("lead") else ""
    top = f'<img class="logo" src="{c.asset("logo_white")}" alt="Herasight">'
    if s.get("clinic_logo"):
        alt = html.escape(plain(s.get("clinic") or "Clinic logo"))
        top = (f'<div style="display:flex;justify-content:space-between;align-items:center;width:1664px">{top}'
               f'<div class="clinictile"><img src="{c.asset(s["clinic_logo"])}" alt="{alt}"></div></div>')
    long = len(plain(s.get("title"))) > 40
    csize, cper = (' style="font-size:96px"', 26) if long else ("", 21)
    inner = (f'{MOTIF}\n{top}\n'
             f'<div class="covermain">\n<p class="eyebrow">{T(s.get("eyebrow", "For IVF clinics"), bind=False)}</p>\n'
             f'<h1{csize}>{T(balance(s.get("title"), cper), bind=False)}</h1>\n{lead}\n</div>\n'
             f'<div class="coverfoot"><p>{T(s.get("url", "www.herasight.com"), bind=False)}</p>{right}</div>')
    return "dark cover", "", inner


def brandlabel(label):
    """Product names read 'Herasight PGT-M'; anything else stands alone."""
    return f"Herasight {label}" if re.match(r"(PGT|NeuroRisk|Impute)", label or "") else label


def tracker(c, s):
    labs = c.spec.get("_tracker") or []
    if not (2 <= len(labs) <= 6):
        return ""
    cur = s.get("_secno")
    cells = "".join(
        f'<div class="trk{" on" if i + 1 == cur else ""}"><p class="trkn">{i + 1:02d}</p><p>{T(l, bind=False)}</p></div>'
        for i, l in enumerate(labs))
    return f'<div class="tracker">{cells}</div>'


def t_section(c, s):
    num = f'<p class="secnum fadein" style="--i:0">{s.get("_secno", 0):02d}</p>' if s.get("number", True) and not s.get("points") else ""
    lead = f'<p class="lead">{T(s["lead"])}</p>' if s.get("lead") else ""
    pts = ""
    if s.get("points"):
        pts = '<div class="points">' + "".join(
            f'<div{cls("point", i + 1)}><p class="eyebrow">{T(p.get("eyebrow"), bind=False)}</p><p>{T(p.get("text"))}</p></div>'
            for i, p in enumerate(s["points"])) + "</div>"
    eb = s.get("eyebrow") or (brandlabel(s["label"]) if s.get("label") else f'Section {s.get("_secno", 0):02d}')
    long = len(plain(s.get("title"))) > 30
    size = ' style="font-size:100px"' if long else ""
    per = (30 if long else 25) if not s.get("points") else (38 if long else 30)
    inner = (f'{num}\n<div class="dividermain">\n<div class="secrule"></div>\n<p class="eyebrow">{T(eb, bind=False)}</p>\n'
             f'<h1{size}>{T(balance(s.get("title"), per), bind=False)}</h1>\n{lead}\n</div>\n{pts}\n'
             + (tracker(c, s) if not s.get("points") else "")
             + (f'\n{footer(c, s)}' if s.get("foot") else ""))
    return "dark divider", "", inner


def t_statement(c, s):
    tone = {"accent": "accent", "dark": "dark", "light": "", "paper": "paper"}.get(s.get("tone", "accent"), "accent")
    eb = f'<p class="eyebrow">{T(s["eyebrow"], bind=False)}</p>' if s.get("eyebrow") else ""
    sub = f'<p class="saysub">{T(s["sub"])}</p>' if s.get("sub") else ""
    size = ""
    n = len(plain(s.get("text")))
    if n > 90:
        size = ' style="font-size:84px"'
    inner = (f'<div class="secrule"></div>\n{eb}\n<p class="say"{size}>{T(balance(s.get("text"), 40 if n > 90 else 34), bind=False)}</p>\n{sub}\n{footer(c, s)}')
    return (tone + " statement").strip(), "", inner


def t_quote(c, s):
    tone = "dark" if s.get("tone") == "dark" else ("paper" if s.get("tone") == "paper" else "")
    role = f'<p class="role">{T(s["role"], bind=False)}</p>' if s.get("role") else ""
    inner = (f'<p class="qmark">\u201c</p>\n<p class="qtext">{T(balance(s.get("text"), 44), bind=False)}</p>\n'
             f'<div class="qby"><p class="who">{T(s.get("who"), bind=False)}</p>{role}</div>\n{footer(c, s)}')
    return (tone + " quote").strip(), "", inner


def t_cards(c, s):
    cards = s.get("cards", [])
    n = len(cards)
    tight = n >= 4
    rv = bool(s.get("reveal"))
    out = []
    for i, cd in enumerate(cards):
        k = "card tight" if tight else "card"
        p = [f'<div{cls(k, i, rv)}>']
        if cd.get("icon"):
            if cd["icon"] not in ICONS:
                c.warn.append(f"{s['_id']}: unknown icon {cd['icon']}")
            p.append(f'<div class="iconchip"><x-icon name="{cd["icon"]}"></x-icon></div>')
        if cd.get("num") or s.get("numbered"):
            p.append(f'<p class="cnum">{T(cd.get("num", i + 1), bind=False)}</p>')
        if cd.get("name"):
            fs = ' style="font-size:60px"' if (n >= 3 and len(plain(cd["name"])) > 9) else ""
            p.append(f'<p class="name"{fs}>{T(cd["name"], bind=False)}</p>')
        if cd.get("h"):
            p.append(f'<h3>{T(cd["h"])}</h3>')
        if cd.get("sub"):
            p.append(f'<p class="sub">{T(cd["sub"])}</p>')
        if cd.get("body"):
            p.append(f'<p class="cbody">{T(cd["body"])}</p>')
        if cd.get("ticks"):
            p.append('<div class="ticks">' + "".join(f'<p class="tick">{T(t)}</p>' for t in cd["ticks"]) + "</div>")
        p.append("</div>")
        out.append("\n".join(p))
    gap = 20 if n >= 5 else (28 if n == 4 else 40)
    body = f'<div class="row" style="gap:{gap}px;align-items:stretch">\n' + "\n".join(out) + "\n</div>"
    body += "\n" + callout(s.get("note"), n) if s.get("note") else ""
    return wrap(c, s, body, s.get("bg", ""))


def t_panels(c, s):
    out = []
    for i, p in enumerate(s.get("panels", [])):
        sub = f'<p class="psub">{T(p["sub"])}</p>' if p.get("sub") else ""
        out.append(f'<div{cls("panel", i, bool(s.get("reveal")))}><p class="eyebrow">{T(p.get("eyebrow"), bind=False)}</p>'
                   f'<p class="pstate">{T(p.get("text"), bind=False)}</p>{sub}</div>')
    body = '<div class="row" style="align-items:stretch;min-height:500px">\n' + "\n".join(out) + "\n</div>"
    return wrap(c, s, body, s.get("bg", "paper"))


def t_tones(c, s):
    tones = ["navy", "slate", "sky"]
    out = []
    for i, p in enumerate(s.get("panels", [])[:3]):
        lines = "".join(f'<p class="tline">{T(l)}</p>' for l in p.get("lines", []))
        cap = f'<p class="tcap">{T(p["cap"])}</p>' if p.get("cap") else ""
        out.append(f'<div{cls("tone " + tones[i], i)}><p class="eyebrow">{T(p.get("eyebrow"), bind=False)}</p>'
                   f'<p class="tbig">{T(p.get("big"), bind=False)}</p>{cap}{lines}</div>')
    body = '<div class="row" style="gap:32px;align-items:stretch;min-height:560px">\n' + "\n".join(out) + "\n</div>"
    return wrap(c, s, body, s.get("bg", ""))


def t_versus(c, s):
    us, them, why = s.get("us", {}), s.get("them", {}), s.get("why", {})
    ussub = f'<p class="psub" style="color:#BDC6D3">{T(us["sub"])}</p>' if us.get("sub") else ""
    left = ('<div class="vs rise" style="--i:0;flex:1.15">'
            f'<div class="vscol us" style="flex:1.5;padding:36px 44px"><p class="eyebrow">{T(us.get("label", "Herasight"), bind=False)}</p>'
            f'<p class="vsbig">{T(us.get("big"), bind=False)}</p>{ussub}</div>'
            f'<div class="vscol them" style="flex:1;padding:36px 32px"><p class="eyebrow">{T(them.get("label", "Others"), bind=False)}</p>'
            f'<p class="vsthem">{T(them.get("text"))}</p></div></div>')
    whyh = ""
    if why:
        whyh = (f'<div class="why rise" style="--i:1"><p class="eyebrow">{T(why.get("eyebrow"), bind=False)}</p>'
                f'<p class="whymain">{T(why.get("main"))}</p>'
                + (f'<p class="muted" style="font-size:30px">{T(why["sub"])}</p>' if why.get("sub") else "") + "</div>")
    body = f'<div class="row" style="gap:48px;align-items:stretch">\n{left}\n{whyh}\n</div>'
    needs = s.get("needs")
    if needs:
        cards = "".join(
            f'<div class="card tight rise" style="--i:{i + 2};padding:26px 32px;gap:10px"><p class="cnum" style="font-size:48px">{i + 1}</p><h3>{T(x.get("h"))}</h3>'
            f'<p class="cbody">{T(x.get("body"))}</p></div>' for i, x in enumerate(needs.get("items", [])))
        body += (f'\n<div style="display:flex;flex-direction:column;gap:14px"><p class="eyebrow">{T(needs.get("eyebrow"), bind=False)}</p>'
                 f'<div class="row" style="gap:32px;align-items:stretch">{cards}</div></div>')
    return wrap(c, s, body, s.get("bg", ""))


def t_steps(c, s):
    rows = []
    steps = s.get("steps", [])
    pad = 12 if len(steps) >= 6 else (18 if len(steps) == 5 else 24)
    for i, st in enumerate(steps):
        last = ";border-bottom:1px solid #C9D0D4" if i == len(steps) - 1 else ""
        who = f'<p class="who">{T(st["who"], bind=False)}</p>' if st.get("who") else ""
        rv = bool(s.get("reveal"))
        k = "step fragment" if rv else "step rise"
        rows.append(f'<div class="{k}" style="--i:{i};padding:{pad}px 0{last}"><p class="num">{i + 1}</p>'
                    f'<div class="what"><h3>{T(st.get("name"))}</h3>{who}</div><p class="detail">{T(st.get("detail"))}</p></div>')
    body = '<div class="steps">\n' + "\n".join(rows) + "\n</div>"
    return wrap(c, s, body, s.get("bg", ""))


def t_stats(c, s):
    stats = s.get("stats", [])
    out = []
    for i, st in enumerate(stats):
        n = len(plain(st.get("big")))
        fs = 132 if n <= 6 else (112 if n <= 10 else 92)
        if len(stats) == 1 and not s.get("side"):
            fs = 220 if n <= 6 else 168
        note = f'<p class="snote">{T(st["note"])}</p>' if st.get("note") else ""
        out.append(f'<div{cls("statbox", i)}><p class="sbig" style="font-size:{fs}px">{T(st.get("big"), bind=False)}</p>'
                   f'<p class="slabel">{T(st.get("label"))}</p>{note}</div>')
    side = sidecard(s.get("side"), len(stats))
    body = '<div class="row" style="gap:56px;align-items:stretch">\n' + "\n".join(out) + ("\n" + side if side else "") + "\n</div>"
    body += "\n" + callout(s.get("note"), len(stats) + 1) if s.get("note") else ""
    return wrap(c, s, body, s.get("bg", "paper"))


def t_checks(c, s):
    out = []
    items = s.get("items", [])
    for i, it in enumerate(items):
        flex = max(1.0, min(1.6, len(plain(it.get("label"))) / 13))
        sub = f'<p class="checksub">{T(it["sub"])}</p>' if it.get("sub") else ""
        k = "checkcard fragment" if s.get("reveal") else "checkcard rise"
        out.append(f'<div class="{k}" style="--i:{i};flex:{flex:.2f}"><div class="check">{CHECK_SVG}</div>'
                   f'<p class="checklabel" style="white-space:nowrap">{T(it.get("label"), bind=False)}</p>{sub}</div>')
    body = '<div class="row" style="gap:32px;align-items:stretch">\n' + "\n".join(out) + "\n</div>"
    body += "\n" + callout(s.get("callout") or s.get("note"), len(items)) if (s.get("callout") or s.get("note")) else ""
    return wrap(c, s, body, s.get("bg", "paper"))


def t_tree(c, s):
    root, leaves = s.get("root", {}), s.get("leaves", [])
    n = len(leaves)
    gap, W = 32, 1664
    w = (W - gap * (n - 1)) / n
    paths = "".join(f'<path d="M832 0 C832 70, {w / 2 + i * (w + gap):.0f} 40, {w / 2 + i * (w + gap):.0f} 110"/>' for i in range(n))
    svg = (f'<svg class="fadein" style="--i:1;display:block" width="1664" height="110" viewBox="0 0 1664 110" fill="none" stroke="#3F6FA8" '
           f'stroke-width="2.5" stroke-linecap="round" aria-label="Lines from {html.escape(plain(root.get("name")))} to each test below it">{paths}</svg>')
    lv = "".join(
        f'<div{cls("leaf", i + 2)}><p class="lname">{T(l.get("name"), bind=False)}</p><p class="ltext">{T(l.get("text"))}</p>'
        + (f'<p class="ltag">{T(l["tag"], bind=False)}</p>' if l.get("tag") else "") + "</div>" for i, l in enumerate(leaves))
    rsub = f'<p class="trsub">{T(root["sub"], bind=False)}</p>' if root.get("sub") else ""
    body = ('<div style="display:flex;flex-direction:column;align-items:center">'
            f'<div class="treeroot rise" style="--i:0"><p class="trname">{T(root.get("name"), bind=False)}</p>{rsub}</div></div>\n'
            f'{svg}\n<div class="row" style="gap:{gap}px;align-items:stretch">{lv}</div>')
    k, st, inner = wrap(c, s, body, s.get("bg", ""))
    return k, st, inner.replace('<div class="body">', '<div class="body" style="gap:0">')


def _num(v):
    m = re.search(r"-?\d+(\.\d+)?", str(v))
    return float(m.group()) if m else 0.0


def t_pairs(c, s):
    rows = s.get("rows", [])
    mx = float(s.get("max") or max([max(_num(r.get("a")), _num(r.get("b"))) for r in rows] + [1]) * 1.1)
    leg = s.get("legend", ["Without", "With"])
    out = [f'<div class="legend"><p><span class="swatch"></span>{T(leg[0], bind=False)}</p>'
           f'<p><span class="swatch b"></span>{T(leg[1], bind=False)}</p></div>']
    out[0] = (f'<div class="legend"><div style="display:flex;align-items:center;gap:10px"><div class="swatch"></div><p>{T(leg[0], bind=False)}</p></div>'
              f'<div style="display:flex;align-items:center;gap:10px"><div class="swatch b"></div><p>{T(leg[1], bind=False)}</p></div></div>')
    for i, r in enumerate(rows):
        a, b = _num(r.get("a")) / mx * 100, _num(r.get("b")) / mx * 100
        out.append(f'<div{cls("pair", i)}><p class="plabel">{T(r.get("label"), bind=False)}</p><div class="pairbars">'
                   f'<div class="pbar"><div class="pfill" style="width:{a:.1f}%;min-width:6px"></div><p class="pval">{T(r.get("a"), bind=False)}</p></div>'
                   f'<div class="pbar"><div class="pfill b" style="width:{b:.1f}%"></div><p class="pval b">{T(r.get("b"), bind=False)}</p></div>'
                   '</div></div>')
    out.append('<div style="border-top:1px solid #C9D0D4"></div>')
    chart = '<div style="flex:1.8;display:flex;flex-direction:column;gap:0">' + "\n".join(out) + "</div>"
    chart = chart.replace('<div class="legend">', '<div class="legend" style="padding:0 0 14px">', 1)
    side = sidecard(s.get("side"), len(rows))
    body = f'<div class="row" style="gap:64px;align-items:center">\n{chart}\n{side}\n</div>'
    return wrap(c, s, body, s.get("bg", ""))


def t_bars(c, s):
    rows = s.get("rows", [])
    base = float(s.get("base", 0))
    mx = float(s.get("max") or max([_num(r.get("value")) for r in rows] + [1]))
    out = []
    if s.get("caption"):
        out.append(f'<p class="chartcap" style="padding:0 0 14px">{T(s["caption"])}</p>')
    for i, r in enumerate(rows):
        pct = max(2.0, (_num(r.get("value")) - base) / (mx - base) * 100)
        fill = "bfill navy" if r.get("highlight") else "bfill"
        out.append(f'<div{cls("bar", i)}><p class="blabel">{T(r.get("label"), bind=False)}</p>'
                   f'<div class="btrack"><div class="{fill}" style="width:{pct:.1f}%"></div></div>'
                   f'<p class="bval">{T(r.get("display", r.get("value")), bind=False)}</p></div>')
    chart = '<div style="flex:1.7;display:flex;flex-direction:column;gap:0">' + "\n".join(out) + "</div>"
    side = sidecard(s.get("side"), len(rows))
    body = f'<div class="row" style="gap:56px;align-items:center">\n{chart}\n{side}\n</div>'
    return wrap(c, s, body, s.get("bg", "paper"))


def t_table(c, s):
    cols = s.get("columns", [])
    us = s.get("us", 1)
    ws = s.get("widths") or ([34] + [round(66 / max(1, len(cols) - 1), 1)] * (len(cols) - 1))
    USC, THEMC = ' class="us"', ' class="them"'
    head = "".join(f'<th{USC if i == us else ""} style="width:{ws[i]}%">{T(x, bind=False)}</th>' for i, x in enumerate(cols))
    rows = []
    for r in s.get("rows", []):
        tds = "".join(f'<td{USC if i == us else (THEMC if i > 0 else ' class="lab"')}>{T(x, bind=False)}</td>' for i, x in enumerate(r))
        rows.append(f"<tr>{tds}</tr>")
    fs = 28 if len(s.get("rows", [])) <= 7 else 26
    roomy = " roomy" if len(s.get("rows", [])) <= 6 else ""
    body = f'<table class="cmp{roomy} rise" style="--i:0;font-size:{fs}px">\n<tr>{head}</tr>\n' + "\n".join(rows) + "\n</table>"
    body += "\n" + callout(s.get("note"), 1) if s.get("note") else ""
    return wrap(c, s, body, s.get("bg", ""))


def t_timeline(c, s):
    items = s.get("items", [])
    out = []
    for i, it in enumerate(items):
        line = '<div class="tlline"></div>' if i < len(items) - 1 else '<div class="tlline" style="background:none"></div>'
        when = f'<p class="tlwhen">{T(it["when"], bind=False)}</p>' if it.get("when") else ""
        out.append(f'<div{cls("tlitem", i)}><div class="tltop"><div class="tldot"></div>{line}</div>{when}'
                   f'<h3>{T(it.get("h"))}</h3><p class="tltext">{T(it.get("text"))}</p></div>')
    body = '<div class="tl">\n' + "\n".join(out) + "\n</div>"
    body += "\n" + callout(s.get("note"), len(items)) if s.get("note") else ""
    return wrap(c, s, body, s.get("bg", ""))


def t_agenda(c, s):
    items = s.get("items", [])
    out = []
    for i, it in enumerate(items):
        if isinstance(it, str):
            it = {"t": it}
        last = ' style="--i:%d;border-bottom:1px solid #C9D0D4"' % i if i == len(items) - 1 else f' style="--i:{i}"'
        d = f'<p class="agd">{T(it["d"])}</p>' if it.get("d") else ""
        out.append(f'<div class="agitem rise"{last}><p class="agn">{i + 1:02d}</p><p class="agt">{T(it.get("t"), bind=False)}</p>{d}</div>')
    body = '<div class="agenda">\n' + "\n".join(out) + "\n</div>"
    return wrap(c, s, body, s.get("bg", ""))


def t_flow(c, s):
    steps = s.get("steps", [])
    out = []
    for i, st in enumerate(steps):
        a = art(st.get("art", ""))
        scale = ""
        if st.get("art") == "scale":
            scale = ('<div style="display:flex;justify-content:space-between;width:280px"><p class="small muted">Low</p>'
                     '<p class="small muted">High</p></div>')
            a = f'<div style="display:flex;flex-direction:column;align-items:center;gap:6px">{a}{scale}</div>'
        fart = f'<div class="fart">{a}</div>' if a else ""
        out.append(f'<div{cls("flowcard", i)}><p class="eyebrow">Step {i + 1}</p><p class="fname">{T(st.get("name"), bind=False)}</p>'
                   f'{fart}<p>{T(st.get("text"))}</p></div>')
        if i < len(steps) - 1:
            out.append('<div class="flowarrow"><x-shape kind="arrow-right"></x-shape></div>')
    body = '<div class="row" style="gap:20px;align-items:stretch">\n' + "\n".join(out) + "\n</div>"
    return wrap(c, s, body, s.get("bg", "paper"))


def t_image(c, s):
    fit = "splitimg contain" if s.get("fit") == "contain" else "splitimg"
    alt = f' alt="{html.escape(s["alt"])}"' if s.get("alt") else ""
    img = f'<div class="{fit} fadein" style="--i:0;flex:{s.get("ratio", 1)}"><img src="{c.asset(s.get("img", ""))}"{alt}></div>'
    tx = ['<div class="splittext rise" style="--i:1">']
    if s.get("label"):
        tx.append(f'<p class="eyebrow">{T(s["label"], bind=False)}</p>')
    if s.get("main"):
        tx.append(f'<p class="smain">{T(s["main"], bind=False)}</p>')
    if s.get("body"):
        tx.append(f'<p>{T(s["body"])}</p>')
    if s.get("ticks"):
        tx.append('<div class="ticks">' + "".join(f'<p class="tick">{T(t)}</p>' for t in s["ticks"]) + "</div>")
    tx.append("</div>")
    parts = [img, "\n".join(tx)]
    if s.get("side") == "right":
        parts.reverse()
    body = '<div class="split">\n' + "\n".join(parts) + "\n</div>"
    return wrap(c, s, body, s.get("bg", ""))


def t_figure(c, s):
    alt = f' alt="{html.escape(s["alt"])}"' if s.get("alt") else ""
    fit = ";object-fit:cover" if s.get("fit") == "cover" else ""
    pad = ";padding:0" if s.get("fit") == "cover" else ""
    ih = 580 if s.get("fit") == "cover" else 530
    body = f'<div class="figure fadein" style="--i:0{pad}"><img src="{c.asset(s.get("img", ""))}"{alt} style="height:{ih}px{fit}"></div>'
    side = sidecard(s.get("side"), 1)
    if side:
        body = f'<div class="row" style="gap:48px;align-items:stretch"><div style="flex:2;display:flex">{body}</div>{side}</div>'
    return wrap(c, s, body, s.get("bg", ""))


def t_team(c, s):
    ppl = s.get("people", [])
    two = len(ppl) <= 4
    out = []
    for i, p in enumerate(ppl):
        alt = html.escape(plain(p.get("name")))
        img = f'<img src="{c.asset(p["img"])}" alt="{alt}">' if p.get("img") else ""
        bio = f'<p class="pbio">{T(p["bio"])}</p>' if p.get("bio") else ""
        out.append(f'<div{cls("person", i)}>{img}<div class="ptext"><p class="pname">{T(p.get("name"), bind=False)}</p>'
                   f'<p class="prole">{T(p.get("role"), bind=False)}</p>{bio}</div></div>')
    body = f'<div class="people{" two" if two else ""}">\n' + "\n".join(out) + "\n</div>"
    if s.get("lead"):
        body = f'<p class="teamlead rise" style="--i:0">{T(s["lead"])}</p>\n' + body
    return wrap(c, s, body, s.get("bg", ""))


def t_close(c, s):
    rows = "".join(f'<div class="contact"><p class="k">{T(k, bind=False)}</p><p class="v">{T(v, bind=False)}</p></div>'
                   for k, v in s.get("contacts", DEFAULT_CONTACTS))
    inner = ('<div class="row" style="gap:96px;align-items:flex-start">\n'
             '<div style="flex:1;display:flex;flex-direction:column;gap:28px">\n'
             f'<p class="eyebrow">{T(s.get("eyebrow", "Next step"), bind=False)}</p>\n<h1>{T(s.get("title", "Book a call"), bind=False)}</h1>\n'
             f'<p class="lead">{T(s.get("lead", "Get pricing and set up your clinic. Scan to pick a time with Mathew Eyre."))}</p>\n'
             f'<div class="qrtile"><img src="{c.asset("qr")}" alt="QR code to book a call with Herasight"></div>\n</div>\n'
             '<div style="width:700px;display:flex;flex-direction:column;gap:0;padding:212px 0 0">\n'
             f'<img class="logo" src="{c.asset("logo_white")}" alt="Herasight" style="margin:0 0 32px">\n{rows}\n</div>\n</div>\n'
             f'<p class="legal">{LEGAL}</p>')
    return "dark", "padding:112px 128px 200px", inner


def t_raw(c, s):
    h = s.get("html")
    if h is None and s.get("file"):
        p = s["file"] if os.path.isabs(s["file"]) else os.path.join(s.get("_dir", MODULES), s["file"])
        h = open(p, encoding="utf-8").read()
    m = re.search(r"<section([^>]*)>(.*)</section>", h, re.S)
    attrs, inner = m.group(1), m.group(2)
    am = re.search(r"<aside>(.*?)</aside>", inner, re.S)
    if am and not s.get("notes"):
        s["_rawnotes"] = am.group(1).strip()
    inner = re.sub(r"\s*<aside>.*?</aside>\s*", "\n", inner, flags=re.S).strip()
    # v1 header and footer -> v2
    hm = re.search(r'<div class="head">\s*<div class="headtext">\s*<p class="eyebrow">(.*?)</p>\s*<h2>(.*?)</h2>\s*</div>\s*<img class="logo"[^>]*>\s*</div>', inner, re.S)
    if hm:
        new = ('<div class="hd">\n<div class="hdrow">\n<div class="headtext">\n'
               f'<p class="eyebrow">{hm.group(1)}</p>\n<h2>{hm.group(2)}</h2>\n</div>\n'
               f'<img class="logo" src="{c.asset("logo_navy")}" alt="Herasight">\n</div>\n'
               '<div class="rule"><div class="rule-a"></div><div class="rule-b"></div></div>\n</div>')
        inner = inner.replace(hm.group(0), new)
        s.setdefault("title", re.sub(r"<[^>]+>", "", hm.group(2)))
    fm = re.search(r'<div class="foot"[^>]*>\s*<p[^>]*>(.*?)</p>\s*<p>\d*</p>\s*</div>', inner, re.S)
    if fm:
        left = fm.group(1) if s.get("keep_foot") or fm.group(1).lstrip().startswith(("†", "*", "Source", "Hypothetical", "All of Us")) else None
        s2 = dict(s)
        if left and not s.get("foot"):
            s2["foot"] = None
            ft = (f'<div class="ft"><div class="ftrule"></div><div class="ftrow"><p>{left}</p><p class="pg">{s.get("_n", "")}</p></div></div>')
        else:
            ft = footer(c, s2)
        if not s.get("rule"):
            ft = ft.replace('<div class="ft">', '<div class="ft bare">')
        inner = inner.replace(fm.group(0), ft)
    for k, v in (s.get("swap") or {}).items():
        inner = inner.replace(k, c.asset(v))
    bm = c.assets.get("blobmap") or {}
    inner = re.sub(r"/_blob/([0-9a-f]{32})", lambda m: "/_blob/" + bm.get(m.group(1), m.group(1)), inner)
    km = re.search(r'class="([^"]*)"', attrs)
    sm = re.search(r'style="([^"]*)"', attrs)
    return (km.group(1) if km else ""), (sm.group(1) if sm else ""), inner


TYPES = {
    "cover": t_cover, "section": t_section, "statement": t_statement, "quote": t_quote, "cards": t_cards,
    "panels": t_panels, "tones": t_tones, "versus": t_versus, "steps": t_steps, "stats": t_stats,
    "checks": t_checks, "tree": t_tree, "pairs": t_pairs, "bars": t_bars, "table": t_table,
    "timeline": t_timeline, "agenda": t_agenda, "flow": t_flow, "image": t_image, "figure": t_figure,
    "team": t_team, "close": t_close, "raw": t_raw,
}
NOFOOT = {"cover", "close"}

# ------------------------------------------------------------------ modules and expansion


def load_module(name):
    p = os.path.join(MODULES, name + ".json")
    if not os.path.exists(p):
        sys.exit(f"No module '{name}'. Run: deck.py list")
    m = json.load(open(p, encoding="utf-8"))
    for s in m["slides"]:
        s["_dir"] = MODULES
        s["_module"] = name
        if m.get("label"):
            s["_mlabel"] = m["label"]
        if m.get("css"):
            s["_css"] = m["css"]
    return m


def expand(spec):
    out = []
    for s in spec.get("slides", []):
        if "use" in s:
            name, _, one = s["use"].partition("/")
            m = load_module(name)
            picked = [x for x in m["slides"] if (not one or x.get("id") == one)]
            if s.get("only"):
                picked = [x for x in picked if x.get("id") in s["only"]]
            if s.get("skip"):
                picked = [x for x in picked if x.get("id") not in s["skip"]]
            if not picked:
                sys.exit(f"Nothing matched {s['use']}")
            for x in picked:
                x = copy.deepcopy(x)
                if one:
                    x.update({k: v for k, v in s.items() if k not in ("use", "only", "skip")})
                out.append(x)
        else:
            out.append(copy.deepcopy(s))
    return out


def prepare(spec):
    slides = expand(spec)
    seen, secno, cur_label, cur_footer, cur_mod = {}, 0, None, None, None
    tracker_labels = [s.get("label") or plain(s.get("title")) for s in slides if s.get("type") == "section"]
    spec["_tracker"] = tracker_labels if all(len(l) <= 26 for l in tracker_labels) else []
    for i, s in enumerate(slides):
        t = s.get("type")
        if t not in TYPES:
            sys.exit(f"Slide {i + 1}: unknown type '{t}'. Types: {', '.join(TYPES)}")
        base = s.get("id") or ("cover" if t == "cover" else "close" if t == "close" else slug(s.get("title") or s.get("text") or t))
        sid, k = base, 2
        while sid in seen:
            sid, k = f"{base}-{k}", k + 1
        seen[sid] = 1
        s["_id"], s["_n"] = sid, i + 1
        if t == "section":
            secno += 1
            s["_secno"] = secno
            cur_label = s.get("label")
            cur_footer = s.get("footer") or (brandlabel(cur_label) if cur_label else None)
            cur_mod = s.get("_module")
        elif s.get("_mlabel") and s.get("_module") != cur_mod:
            # a module dropped in without its own divider carries its own label
            cur_footer, cur_mod = brandlabel(s["_mlabel"]), s.get("_module")
        s["_footer"] = cur_footer
        s["_section_eyebrow"] = cur_footer
    return slides


def render(spec, assets):
    c = Ctx(spec, assets)
    slides = prepare(spec)
    files, sections = {}, {"s0": {"description": spec.get("about") or spec.get("title", "Deck"), "start": slides[0]["_id"]}}
    for s in slides:
        klass, style, inner = TYPES[s["type"]](c, s)
        notes = s.get("notes") or s.get("_rawnotes") or ""
        nh = notes if s.get("_rawnotes") and not s.get("notes") else N(notes)
        hidden = " hidden" if s.get("hidden") else ""
        k = f' class="{klass}"' if klass else ""
        st = f' style="{style}"' if style else ""
        tr = s.get("transition", "fade")
        files[s["_id"]] = (f'<section id="{s["_id"]}"{k} data-transition="{tr}"{st}{hidden}>\n{inner}\n'
                           f'<aside>{nh}</aside>\n</section>\n')
        if s["type"] == "section":
            sections[f's{s["_secno"]}'] = {"description": s.get("desc") or plain(f'{s.get("title", "")}. {s.get("lead", "")}'), "start": s["_id"]}
        s["_html"], s["_notes"] = files[s["_id"]], notes
    deck = {
        "v": 5, "createdOnFiles": {"v": 1, "at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")},
        "lists": "css", "format": {"v": 1, "shared": ["project/deck.css"]}, "title": spec.get("title", "Herasight deck"),
        "cover": slides[0]["_id"], "order": [s["_id"] for s in slides], "sections": sections, "faces": FACES, "designSystems": [],
    }
    return c, slides, files, deck


# ------------------------------------------------------------------ checks

BANNED = ["revolutionary", "cutting-edge", "cutting edge", "game-chang", "seamless", "world-class", "best-in-class",
          "state-of-the-art", "guarantee", "breakthrough", "leverage", "delve", "empower", "holistic", "synergy",
          "unparalleled", "unmatched", "groundbreaking", "transformative", "healthy baby", "perfect", "robust",
          "designer bab", "risk-free", "100% accurate", "elevate", "supercharge", "tapestry", "testament"]
TELLS = [r"\bnot just\b", r"\bisn[’']t just\b", r"\bmore than just\b", r"\bit[’']s not\b.*\bit[’']s\b", r"\bnot only\b.*\bbut\b",
         r"\bin today[’']s\b", r"\blet[’']s dive\b", r"\bat the end of the day\b", r"\bwhen it comes to\b"]
COMPETITORS = ["Orchid", "Genomic Prediction", "LifeView", "Igenomix", "CooperGenomics", "Cooper Genomics", "Natera",
               "Nucleus", "Juno Genetics", "Invitae", "Myriad", "Progenesis", "Ovation", "Reprogenetics", "Yikon"]


def visible(h):
    h = re.sub(r"<aside>.*?</aside>", "", h, flags=re.S)
    h = re.sub(r"<svg.*?</svg>", "", h, flags=re.S)
    h = re.sub(r'<div class="ft">.*?</div></div>', "", h, flags=re.S)
    h = re.sub(r'<p class="legal">.*?</p>', "", h, flags=re.S)
    h = re.sub(r"<(br|/p|/h\d|/div|/td|/th)>", " ", h)
    return html.unescape(re.sub(r"<[^>]+>", "", h)).replace(NBSP, " ")


def check(spec, slides, ctx):
    errs, warns = [], list(ctx.warn)
    evergreen = spec.get("evergreen", True)
    allow = [a.lower() for a in spec.get("allow", [])]

    rawids = {s["_id"] for s in slides if s["type"] == "raw"}

    def bad(sid, msg, level="ERROR"):
        if sid in rawids and level == "ERROR":
            level, msg = "WARN", "borrowed slide, fix at the source or rewrite: " + msg
        (errs if level == "ERROR" else warns).append(f"{sid}: {msg}")

    for s in slides:
        sid, h = s["_id"], s["_html"]
        vis = visible(h)
        ft = html.unescape(re.sub(r"<[^>]+>", " ", " ".join(re.findall(r'<div class="ftrow">(.*?)</div>', h, flags=re.S))))
        notes = s.get("_notes") or ""
        ok = [a.lower() for a in s.get("allow", [])] + allow
        both = vis + " " + ft + " " + notes
        if re.search(r"[\u2014\u2013]", both):
            bad(sid, "em or en dash. Use a comma, a full stop or 'to'.")
        if re.search(r"[$€£]\s?\d|\d\s?(USD|dollars)\b", both):
            bad(sid, "price on a slide or in notes. Pricing is 'book a call'.")
        if re.search(r"\b(fee|fees|surcharge|shipping cost)\b", vis + " " + ft, re.I) and "fee" not in ok:
            bad(sid, "mentions a fee. Remove it (pricing is 'book a call').")
        for b in BANNED:
            if b in (vis + " " + notes).lower() and b not in ok:
                bad(sid, f"sales word '{b}'. Say the plain fact instead.", "WARN")
        for t in TELLS:
            if re.search(t, vis + " " + notes, re.I):
                bad(sid, f"AI-sounding construction ({t}). Rewrite as a plain statement.", "WARN")
        for comp in COMPETITORS:
            if re.search(r"\b" + re.escape(comp) + r"\b", vis + " " + ft) and comp.lower() not in ok:
                bad(sid, f"names a competitor ({comp}). Say 'Others' or 'Standard PGT-A'.")
        if re.search(r"\b\d+\s?-\s?\d+\s?(weeks|days|hours|months|years|%|cells|Mb)", both):
            bad(sid, "number range with a hyphen. Write '2 to 3 weeks'.", "WARN")
        if re.search(r"\[(pending|tbd|todo)|lorem ipsum|\bTBD\b|\bXX+\b", both, re.I):
            bad(sid, "placeholder or [Pending] tag left in the deck.")
        if re.search(r"biops\w+[^.]{0,60}\b(harm|damage|risk to the embryo|safe)\b", both, re.I):
            bad(sid, "talks about whether biopsy harms embryos. Remove.")
        if re.search(r"\bNew York\b|\bNY\b|\bNYS\b", vis):
            bad(sid, "New York reference. No NY-targeted PGT-M material.", "WARN")
        if evergreen and s["type"] in ("cover", "section", "close") and re.search(
                r"\b(January|February|March|April|May|June|July|August|September|October|November|December|Q[1-4])\b.{0,6}\b20\d\d\b|\b20\d\d\b", vis):
            bad(sid, "date on an evergreen deck.", "WARN")
        for m in re.finditer(r"font-size:\s*(\d+)px", h):
            if int(m.group(1)) < 24:
                bad(sid, f"text at {m.group(1)}px. Nothing under 24px.")
        if "<text" in h:
            bad(sid, "<text> inside an svg. Labels must be <p> elements over the drawing.", "WARN")
        if not notes.strip():
            bad(sid, "no speaker notes.")
        elif len(notes.split()) < 12 and s["type"] not in ("cover",):
            bad(sid, "speaker notes are very short. Write what the presenter says.", "WARN")
        if s["type"] not in ("cover", "close", "section", "statement", "quote", "raw", "table", "team", "steps", "agenda", "timeline"):
            body = vis
            for k in ("title", "eyebrow"):
                body = body.replace(plain(s.get(k) or ""), "", 1)
            wc = len(body.split())
            if wc > 75 and not s.get("dense"):
                bad(sid, f"{wc} words on the slide. Cut or split it (aim for under 45).", "WARN")
        title = plain(s.get("title"))
        if s["type"] not in ("cover", "section", "close", "raw") and len(title) > 44:
            bad(sid, f"title is {len(title)} characters and will wrap. Shorten it.", "WARN")
        if title.endswith(".") and s["type"] not in ("cover", "section", "statement") and title.count(".") == 1:
            bad(sid, "slide title ends with a full stop.", "WARN")
    last = slides[-1]
    if LEGAL not in html.unescape(last["_html"]):
        errs.append(f"{last['_id']}: the legal line must be verbatim on the last slide (use a 'close' slide).")
    if slides[0]["type"] != "cover":
        warns.append("first slide is not a cover.")
    return errs, warns


# ------------------------------------------------------------------ change file

def change_file(spec, slides, link="[add link]"):
    today = datetime.date.today().strftime("%b %-d, %Y")
    rows, pend = [], []
    for s in slides:
        status = s.get("status") or ("Approved" if s.get("_module") and not s.get("pending") else ("n/a" if s["type"] in ("section", "cover") else "Pending"))
        if s.get("pending"):
            status = "Pending"
            for p in s["pending"]:
                p = p if isinstance(p, dict) else {"claim": p}
                pend.append(f'| {p.get("claim")} | {s["_n"]} | {p.get("signoff", "Mat")} |')
        src = s.get("based_on") or (f'Module {s["_module"]}/{s.get("id", "")}' if s.get("_module") else "New")
        title = plain(s.get("title") or s.get("text") or s["type"])
        rows.append(f'| {s["_n"]} | {title} | {s["type"]} | {src} | {s.get("change", "")} | {status} |')
    return (f'# {spec.get("title")}: changes and sign-off\n\n'
            f'- **Deck:** {spec.get("title")}\n- **Link:** {link}\n- **Date:** {today}\n- **Slides:** {len(slides)}\n'
            f'- **Audience:** {spec.get("audience", "Clinicians")}\n- **Style:** Herasight deck system v2\n\n'
            '## Slide by slide\n\n| # | Slide | Type | Based on | What changed | Claims |\n|---|---|---|---|---|---|\n'
            + "\n".join(rows) + '\n\n## Pending claims and sign-off\n\n| Claim | Slide | Sign-off |\n|---|---|---|\n'
            + ("\n".join(pend) if pend else "| None | | |") + '\n\n## Open questions for Mat\n\nNone.\n')


# ------------------------------------------------------------------ commands

BRANDFILES = {"logo_navy": "brand/logo-navy.png", "logo_white": "brand/logo-white.png", "qr": "brand/qr-booking.png"}


def bundled(key):
    """Path of an image that ships with the skill, or None."""
    if key in BRANDFILES:
        return os.path.join(SKILL, "assets", BRANDFILES[key])
    for d in ("people", "photos"):
        for ext in (".jpg", ".png"):
            p = os.path.join(SKILL, "assets", d, key + ext)
            if os.path.exists(p):
                return p
    return None


def sync_assets(path, existing, needed):
    """Keep ROOT/assets.json in step with the deck: one entry per image, with its local file and its uploaded url."""
    out = {k: v for k, v in existing.items() if k == "blobmap"}
    missing = []
    for k in needed:
        v = existing.get(k)
        e = dict(v) if isinstance(v, dict) else {"url": v or ""}
        e.setdefault("url", "")
        if not e.get("file") and bundled(k):
            e["file"] = bundled(k)
        out[k] = e
        if not e["url"]:
            missing.append((k, e.get("file")))
    json.dump(out, open(path, "w", encoding="utf-8"), indent=1)
    return missing


def load_assets(path):
    if path and os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    return {}


def cmd_build(a):
    spec = json.load(open(a.spec, encoding="utf-8"))
    for s in spec.get("slides", []):
        s.setdefault("_dir", os.path.dirname(os.path.abspath(a.spec)))
    root = os.path.abspath(a.out)
    os.makedirs(root, exist_ok=True)
    apath = a.assets or os.path.join(root, "assets.json")
    existing = load_assets(apath)
    c, slides, files, deck = render(spec, existing)
    errs, warns = check(spec, slides, c)
    missing = sync_assets(apath, existing, c.needed)
    sd = os.path.join(root, "project", "slides")
    os.makedirs(sd, exist_ok=True)
    keep = set(files)
    for f in os.listdir(sd):
        if f.endswith(".html") and f[:-5] not in keep:
            os.remove(os.path.join(sd, f))
    for sid, h in files.items():
        open(os.path.join(sd, sid + ".html"), "w", encoding="utf-8").write(h)
    json.dump(deck, open(os.path.join(root, "project", "deck.json"), "w", encoding="utf-8"), ensure_ascii=False)
    css = open(CSS, encoding="utf-8").read()
    extras = [e if os.path.isabs(e) else os.path.join(os.path.dirname(os.path.abspath(a.spec)), e)
              for e in ([spec["extra_css"]] if isinstance(spec.get("extra_css"), str) else spec.get("extra_css", []))]
    extras += sorted({os.path.join(MODULES, s["_css"]) for s in slides if s.get("_css")})
    for ep in extras:
        css = merge_css(css, open(ep, encoding="utf-8").read())
    open(os.path.join(root, "project", "deck.css"), "w", encoding="utf-8").write(css)
    pub = [{"as": "project/deck.json", "path": os.path.join(root, "project", "deck.json")},
           {"as": "project/deck.css", "path": os.path.join(root, "project", "deck.css")}]
    pub += [{"as": f"project/slides/{sid}.html", "path": os.path.join(sd, sid + ".html")} for sid in deck["order"]]
    json.dump(pub, open(os.path.join(root, "publish.json"), "w"), indent=1)
    cf = os.path.join(root, "changes.md")
    open(cf, "w", encoding="utf-8").write(change_file(spec, slides))
    outline = "\n".join(f'{s["_n"]:>3}  {s["type"]:<10} {plain(s.get("title") or s.get("text") or "")}' for s in slides)
    open(os.path.join(root, "outline.txt"), "w", encoding="utf-8").write(outline + "\n")
    print(outline)
    report(errs, warns)
    if missing:
        print(f"\nIMAGES TO UPLOAD ({len(missing)}): upload each file to the deck with upload_asset, put the returned "
              f"/_blob/... path in {apath} as that key's \"url\", then build again.")
        for k, f in missing:
            print(f"  {k:<14} {f or 'NO FILE: supply an image and set file and url'}")
    print(f"\nBuilt {len(slides)} slides in {root}/project. Publish list: {root}/publish.json. Change file draft: {cf}")
    return 1 if errs else 0


def report(errs, warns):
    for w in warns:
        print("WARN  " + w)
    for e in errs:
        print("ERROR " + e)
    print(f"\n{len(errs)} errors, {len(warns)} warnings")


def cmd_check(a):
    spec = json.load(open(a.spec, encoding="utf-8"))
    for s in spec.get("slides", []):
        s.setdefault("_dir", os.path.dirname(os.path.abspath(a.spec)))
    c, slides, files, deck = render(spec, load_assets(a.assets))
    errs, warns = check(spec, slides, c)
    report(errs, warns)
    return 1 if errs else 0


def cmd_new(a):
    rec = json.load(open(RECIPES, encoding="utf-8"))
    if a.recipe not in rec:
        sys.exit(f"No recipe '{a.recipe}'. Recipes: {', '.join(rec)}")
    r = copy.deepcopy(rec[a.recipe])
    r.pop("when", None)
    txt = json.dumps(r, indent=1, ensure_ascii=False)
    if a.clinic:
        txt = txt.replace("{clinic}", a.clinic)
    else:
        txt = re.sub(r',?\s*"clinic": "\{clinic\}"', "", txt)
    open(a.out, "w", encoding="utf-8").write(txt + "\n")
    print(f"Wrote {a.out} from recipe '{a.recipe}'. Edit it, then: deck.py build {a.out} --out <root>")


def css_rules(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return [(m.group(1).strip(), m.group(0).strip()) for m in re.finditer(r"([^{}@]+)\{[^{}]*\}", text)]


def merge_css(base, extra):
    """Add only the rules the Herasight stylesheet does not already define, so borrowed slides keep their own layout."""
    have = {sel for sel, _ in css_rules(base)}
    add = [rule for sel, rule in css_rules(extra) if sel not in have]
    return base + ("\n\n/* ---------- borrowed deck styles ---------- */\n" + "\n".join(add) + "\n" if add else "")


def cmd_borrow(a):
    """Turn the slides of an existing Slides deck (a folder holding project/deck.json) into a reusable module."""
    src = os.path.abspath(a.dir)
    pj = src if os.path.exists(os.path.join(src, "deck.json")) else os.path.join(src, "project")
    deck = json.load(open(os.path.join(pj, "deck.json"), encoding="utf-8"))
    want = a.slides.split(",") if a.slides else deck["order"]
    dest = os.path.join(MODULES, a.name)
    os.makedirs(dest, exist_ok=True)
    slides, blobs = [], set()
    for sid in want:
        h = open(os.path.join(pj, "slides", sid + ".html"), encoding="utf-8").read()
        open(os.path.join(dest, sid + ".html"), "w", encoding="utf-8").write(h)
        blobs.update(re.findall(r"/_blob/([0-9a-f]{32})", h))
        tm = re.search(r"<h[12][^>]*>(.*?)</h[12]>", h, re.S)
        slides.append({"id": sid, "type": "raw", "file": f"{a.name}/{sid}.html",
                       "title": html.unescape(re.sub(r"<[^>]+>", "", tm.group(1))).strip() if tm else sid,
                       "based_on": a.source or deck.get("title", a.name), "status": "Pending"})
    css = os.path.join(pj, "deck.css")
    if os.path.exists(css):
        open(os.path.join(dest, "deck.css"), "w", encoding="utf-8").write(open(css, encoding="utf-8").read())
    mod = {"title": a.title or f"Slides borrowed from {deck.get('title', a.name)}", "css": f"{a.name}/deck.css",
           "source_artifact": a.artifact or "", "blobs": sorted(blobs), "slides": slides}
    json.dump(mod, open(os.path.join(MODULES, a.name + ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"Module '{a.name}': {len(slides)} slides, {len(blobs)} images. Use it in a spec as {{\"use\": \"{a.name}\"}} "
          f"or {{\"use\": \"{a.name}/<slide-id>\"}}.")
    if blobs:
        print("Its images live in the source deck. Copy each one into the new deck with copy_asset (source artifact "
              f"{a.artifact or '<slug>'}); if a copied image gets a new id, add it to assets.json under \"blobmap\": {{\"old\": \"new\"}}.")


def cmd_list(a):
    rec = json.load(open(RECIPES, encoding="utf-8")) if os.path.exists(RECIPES) else {}
    print("RECIPES (deck.py new <recipe>)")
    for k, v in rec.items():
        print(f"  {k:<18} {len(expand(v)):>2} slides  {v.get('when', '')}")
    print("\nMODULES (use in a spec as {\"use\": \"name\"} or {\"use\": \"name/slide-id\"})")
    for f in sorted(os.listdir(MODULES)):
        if f.endswith(".json"):
            m = json.load(open(os.path.join(MODULES, f), encoding="utf-8"))
            print(f"  {f[:-5]:<12} {m.get('title', '')}")
            for s in m["slides"]:
                print(f"      {s.get('id', ''):<16} {s['type']:<10} {plain(s.get('title') or s.get('text') or '')}")
    print("\nSLIDE TYPES\n  " + ", ".join(TYPES))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("spec"); b.add_argument("--out", required=True); b.add_argument("--assets")
    k = sub.add_parser("check"); k.add_argument("spec"); k.add_argument("--assets")
    n = sub.add_parser("new"); n.add_argument("recipe"); n.add_argument("--out", required=True); n.add_argument("--clinic")
    sub.add_parser("list")
    w = sub.add_parser("borrow"); w.add_argument("dir"); w.add_argument("--as", dest="name", required=True)
    w.add_argument("--slides"); w.add_argument("--title"); w.add_argument("--source"); w.add_argument("--artifact")
    a = ap.parse_args()
    sys.exit({"build": cmd_build, "check": cmd_check, "new": cmd_new, "list": cmd_list, "borrow": cmd_borrow}[a.cmd](a) or 0)


if __name__ == "__main__":
    main()
