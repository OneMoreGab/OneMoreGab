#!/usr/bin/env python3
"""Build README images for one repository from a small YAML spec.

Usage:
    python3 make_assets.py <repo>/docs/readme/readme.yml

Writes next to the spec, each in a light and a dark version:
    banner-*.svg        name, one-line pitch, tags
    architecture-*.svg  columns of boxes joined by arrows
    flow-*.svg          numbered steps, left to right
    stats-*.svg         number tiles + horizontal data bars
    terminal.svg        a terminal window with real command output (optional)

SVG text uses the viewer's system fonts: GitHub's image proxy blocks web fonts.
"""
import sys, math, html, pathlib
import yaml

W = 1200
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"


# ---------- colour ----------
def hx(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def to_hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in rgb)


def mix(a, b, t):
    """t=0 -> a, t=1 -> b"""
    a, b = hx(a), hx(b)
    return to_hex([a[i] + (b[i] - a[i]) * t for i in range(3)])


def lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in hx(c))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def themes(colors):
    p = colors.get("primary", "#0b63ce")
    a = colors.get("accent", "#ff7a00")
    light = dict(
        bg=colors.get("background", "#ffffff"), ink=colors.get("ink", "#16181d"),
        muted="#5b6472", line="#e3e6eb", primary=p, accent=a,
        tint=mix(p, "#ffffff", 0.92), tint2=mix(a, "#ffffff", 0.88),
    )
    dbg = colors.get("dark_background", "#0d1117")
    dp = p
    while contrast(dp, dbg) < 4.0:
        dp = mix(dp, "#ffffff", 0.15)
    da = a
    while contrast(da, dbg) < 4.0:
        da = mix(da, "#ffffff", 0.15)
    dark = dict(
        bg=dbg, ink="#e6edf3", muted="#9aa4b2", line="#30363d", primary=dp, accent=da,
        tint=mix(dp, dbg, 0.84), tint2=mix(da, dbg, 0.85),
    )
    # text that sits on a solid primary/accent fill
    for t in (light, dark):
        t["on_primary"] = "#ffffff" if contrast("#ffffff", t["primary"]) >= contrast("#111111", t["primary"]) else "#111111"
        t["on_accent"] = "#ffffff" if contrast("#ffffff", t["accent"]) >= contrast("#111111", t["accent"]) else "#111111"
    return {"light": light, "dark": dark}


# ---------- text ----------
def cw(ch, fs):
    o = ord(ch)
    if o > 0x2E80:
        return fs * 1.0
    if ch in "il.,:;'|!":
        return fs * 0.28
    if ch in "mwMW@":
        return fs * 0.85
    if ch.isupper() or ch.isdigit():
        return fs * 0.64
    if ch == " ":
        return fs * 0.28
    return fs * 0.54


def tw(s, fs):
    return sum(cw(c, fs) for c in str(s))


def tokens(s):
    out, buf = [], ""
    for c in str(s):
        if ord(c) > 0x2E80:
            if buf:
                out.append(buf); buf = ""
            out.append(c)
        elif c == " ":
            buf += c
            out.append(buf); buf = ""
        else:
            buf += c
    if buf:
        out.append(buf)
    return out


def wrap(s, fs, maxw, maxlines=99):
    lines, cur = [], ""
    for t in tokens(s):
        if tw(cur + t, fs) > maxw and cur.strip():
            lines.append(cur.rstrip()); cur = t.lstrip()
        else:
            cur += t
    if cur.strip():
        lines.append(cur.rstrip())
    if len(lines) > maxlines:
        lines = lines[:maxlines]
        while lines[-1] and tw(lines[-1] + "…", fs) > maxw:
            lines[-1] = lines[-1][:-1]
        lines[-1] += "…"
    return lines


def e(s):
    return html.escape(str(s), quote=True)


def text(x, y, s, fs, fill, weight=400, anchor="start", family=FONT, extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{e(family)}" font-size="{fs}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{e(s)}</text>')


def lines_text(x, y, lines, fs, fill, lh=1.35, **kw):
    return "".join(text(x, y + i * fs * lh, l, fs, fill, **kw) for i, l in enumerate(lines))


def svg(h, body, t, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
            f'role="img" aria-label="{e(label)}">'
            f'<rect width="{W}" height="{h}" rx="16" fill="{t["bg"]}" stroke="{t["line"]}"/>{body}</svg>')


def kcol(t):
    return t["accent"] if contrast(t["accent"], t["bg"]) >= 3 else t["primary"]


def heading(t, kicker, title, y=56):
    out = ""
    if kicker:
        out += text(48, y - 26, kicker.upper(), 13, kcol(t), 700, extra='letter-spacing="1.5"')
    out += text(48, y, title, 26, t["ink"], 700)
    return out


# ---------- banner ----------
def banner(spec, t):
    name = spec["name"]
    tag = spec.get("tagline", "")
    kicker = spec.get("kicker", "")
    chips = spec.get("tags", [])[:6]
    h = 300
    b = ""
    # motif on the right: stacked rounded squares in brand colours
    mx, my = 930, 40
    b += f'<rect x="{mx+60}" y="{my+20}" width="180" height="180" rx="36" fill="{t["tint"]}"/>'
    b += f'<rect x="{mx}" y="{my+60}" width="150" height="150" rx="30" fill="{t["primary"]}"/>'
    b += f'<circle cx="{mx+205}" cy="{my+175}" r="38" fill="{t["accent"]}"/>'
    glyph = spec.get("glyph", name[:1].upper())
    b += text(mx + 75, my + 160, glyph, 72, t["on_primary"], 800, "middle")
    # text block
    maxw = 820
    y = 70
    if kicker:
        b += text(56, y, kicker.upper(), 14, kcol(t), 700, extra='letter-spacing="2"')
        y += 50
    else:
        y += 24
    fs = 52
    while tw(name, fs) > maxw and fs > 30:
        fs -= 2
    b += text(54, y, name, fs, t["ink"], 800)
    y += 44
    tl = wrap(tag, 22, maxw, 2)
    b += lines_text(56, y, tl, 22, t["muted"])
    y += 22 * 1.35 * len(tl) + 22
    x = 56
    for c in chips:
        cwid = tw(c, 14) + 28
        if x + cwid > 56 + maxw:
            break
        b += f'<rect x="{x}" y="{y-20}" width="{cwid:.0f}" height="30" rx="15" fill="{t["tint"]}"/>'
        b += text(x + cwid / 2, y, c, 14, t["primary"], 600, "middle")
        x += cwid + 10
    return svg(h, b, t, f"{name}: {tag}")


# ---------- architecture ----------
def architecture(spec, t):
    a = spec["architecture"]
    cols = a["columns"]
    n = len(cols)
    gap = 76
    left, right = 48, 48
    top = 96 if a.get("title") else 40
    colw = (W - left - right - gap * (n - 1)) / n
    item_h = []
    for c in cols:
        hs = []
        for it in c["items"]:
            it = it if isinstance(it, dict) else {"name": it}
            nl = wrap(it["name"], 17, colw - 40, 2)
            ol = wrap(it.get("note", ""), 14, colw - 40, 3) if it.get("note") else []
            hs.append(20 + len(nl) * 23 + (len(ol) * 19 + 4 if ol else 0) + 14)
        item_h.append(hs)
    colh = max(56 + sum(hs) + 12 * (len(hs) - 1) + 20 for hs in item_h)
    cap = wrap(a.get("caption", ""), 14, W - 96, 3) if a.get("caption") else []
    h = int(top + colh + 40 + len(cap) * 19)
    b = heading(t, a.get("kicker", "Architecture"), a.get("title", "")) if a.get("title") else ""
    centers = []
    for i, c in enumerate(cols):
        x = left + i * (colw + gap)
        role = c.get("role", "core" if 0 < i < n - 1 else "edge")
        fill = t["tint"] if role == "core" else t["bg"]
        stroke = t["primary"] if role == "core" else t["line"]
        b += f'<rect x="{x:.1f}" y="{top}" width="{colw:.1f}" height="{colh}" rx="14" fill="{fill}" stroke="{stroke}" stroke-width="{1.5 if role=="core" else 1}"/>'
        b += text(x + 20, top + 34, c["title"].upper(), 13, t["primary"], 700, extra='letter-spacing="1.2"')
        y = top + 56
        for it, ih in zip(c["items"], item_h[i]):
            it = it if isinstance(it, dict) else {"name": it}
            hl = it.get("highlight")
            b += (f'<rect x="{x+12:.1f}" y="{y}" width="{colw-24:.1f}" height="{ih}" rx="10" '
                  f'fill="{t["primary"] if hl else t["bg"]}" stroke="{t["primary"] if hl else t["line"]}"/>')
            nl = wrap(it["name"], 17, colw - 40, 2)
            b += lines_text(x + 26, y + 30, nl, 17, t["on_primary"] if hl else t["ink"], 1.35, weight=650)
            if it.get("note"):
                ol = wrap(it["note"], 14, colw - 40, 3)
                b += lines_text(x + 26, y + 30 + len(nl) * 23 + 2, ol, 14, t["on_primary"] if hl else t["muted"], 1.35)
            y += ih + 12
        centers.append((x, x + colw))
    ay = top + colh / 2
    for i in range(n - 1):
        x1 = centers[i][1] + 6
        x2 = centers[i + 1][0] - 6
        b += f'<line x1="{x1:.1f}" y1="{ay:.1f}" x2="{x2-10:.1f}" y2="{ay:.1f}" stroke="{t["accent"]}" stroke-width="3" stroke-linecap="round"/>'
        b += f'<path d="M{x2-12:.1f},{ay-8:.1f} L{x2:.1f},{ay:.1f} L{x2-12:.1f},{ay+8:.1f}" fill="none" stroke="{t["accent"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
        lab = (cols[i].get("arrow") or "")
        if lab:
            ll = wrap(lab, 12, gap - 10, 3)
            for j, l in enumerate(ll):
                b += text((x1 + x2) / 2, ay - 18 - (len(ll) - 1 - j) * 15, l, 12, t["muted"], 600, "middle")
    if cap:
        b += lines_text(48, top + colh + 34, cap, 14, t["muted"])
    return svg(h, b, t, "Architecture: " + " → ".join(c["title"] for c in cols))


# ---------- flow ----------
def flow(spec, t):
    f = spec["flow"]
    steps = f["steps"]
    n = len(steps)
    per = n if n <= 5 else math.ceil(n / 2)
    rows = math.ceil(n / per)
    top = 96 if f.get("title") else 40
    cellw = (W - 96) / per
    tl = [wrap(s.get("text", ""), 15, cellw - 30, 4) for s in steps]
    hl = [wrap(s["title"], 18, cellw - 30, 2) for s in steps]
    rowh = 70 + max(len(h) for h in hl) * 24 + max(len(x) for x in tl) * 20 + 30
    h = int(top + rows * rowh + 20)
    b = heading(t, f.get("kicker", "How it works"), f.get("title", "")) if f.get("title") else ""
    for r in range(rows):
        y0 = top + r * rowh
        cy = y0 + 28
        idx = list(range(r * per, min(n, (r + 1) * per)))
        if len(idx) > 1:
            x1 = 48 + cellw / 2
            x2 = 48 + (len(idx) - 1) * cellw + cellw / 2
            b += f'<line x1="{x1:.1f}" y1="{cy}" x2="{x2:.1f}" y2="{cy}" stroke="{t["line"]}" stroke-width="3"/>'
        for k, i in enumerate(idx):
            s = steps[i]
            cx = 48 + k * cellw + cellw / 2
            last = i == n - 1
            fill = t["accent"] if last else t["primary"]
            on = t["on_accent"] if last else t["on_primary"]
            b += f'<circle cx="{cx:.1f}" cy="{cy}" r="24" fill="{fill}"/>'
            b += text(cx, cy + 7, str(i + 1), 20, on, 800, "middle")
            b += lines_text(cx, cy + 62, hl[i], 18, t["ink"], 1.3, weight=700, anchor="middle")
            b += lines_text(cx, cy + 62 + len(hl[i]) * 24 + 4, tl[i], 15, t["muted"], 1.35, anchor="middle")
    return svg(h, b, t, "Flow: " + " → ".join(s["title"] for s in steps))


# ---------- stats ----------
def fmt(v):
    if isinstance(v, float) and not v.is_integer():
        return f"{v:,.1f}"
    return f"{int(v):,}"


def stats(spec, t):
    s = spec["stats"]
    tiles = s.get("tiles", [])[:4]
    bars = s.get("bars", [])
    top = 96 if s.get("title") else 40
    y = top
    b = heading(t, s.get("kicker", "By the numbers"), s.get("title", "")) if s.get("title") else ""
    if tiles:
        n = len(tiles)
        g = 16
        tw_ = (W - 96 - g * (n - 1)) / n
        for i, tl in enumerate(tiles):
            x = 48 + i * (tw_ + g)
            b += f'<rect x="{x:.1f}" y="{y}" width="{tw_:.1f}" height="118" rx="12" fill="{t["tint"]}"/>'
            b += text(x + 22, y + 58, tl["value"], 40, t["primary"], 800)
            b += lines_text(x + 22, y + 88, wrap(tl["label"], 14, tw_ - 44, 2), 14, t["muted"], 1.3)
        y += 118 + 36
    if bars:
        if s.get("bars_title"):
            b += text(48, y + 8, s["bars_title"], 17, t["ink"], 700)
            y += 34
        labw = 330
        valw = 150
        trackx = 48 + labw
        trackw = W - 96 - labw - valw
        mx = max(float(x["value"]) for x in bars) or 1
        unit = s.get("unit", "")
        for it in bars:
            v = float(it["value"])
            ll = wrap(it["label"], 16, labw - 20, 2)
            b += lines_text(48, y + 22 - (len(ll) - 1) * 10, ll, 16, t["ink"], 1.25, weight=500)
            b += f'<rect x="{trackx}" y="{y+6}" width="{trackw}" height="22" rx="11" fill="{t["tint"]}"/>'
            bw = max(22, trackw * v / mx)
            col = t["accent"] if it.get("highlight") else t["primary"]
            b += f'<rect x="{trackx}" y="{y+6}" width="{bw:.1f}" height="22" rx="11" fill="{col}"/>'
            b += text(trackx + trackw + 16, y + 23, it.get("display", fmt(v) + unit), 16, t["ink"], 700)
            if it.get("note"):
                b += text(trackx, y + 48, it["note"], 13, t["muted"])
                y += 18
            y += 46
    if s.get("source"):
        sl = wrap("Source: " + s["source"], 13, W - 96, 4)
        y += 6
        b += lines_text(48, y + 10, sl, 13, t["muted"])
        y += 18 * len(sl)
    h = int(y + 28)
    return svg(h, b, t, "Stats: " + "; ".join(f'{x["label"]} {x.get("display", x["value"])}' for x in tiles + bars))


# ---------- terminal ----------
def terminal(spec, t):
    tm = spec["terminal"]
    lines = tm["lines"]
    bg, fg, dim = "#0f1419", "#d6deeb", "#7f8c98"
    pr = t["primary"] if contrast(t["primary"], bg) >= 3 else mix(t["primary"], "#ffffff", 0.5)
    fs, lh = 16, 25
    shown = []
    for l in lines:
        shown += wrap(l, fs * 1.08, W - 80, 6) or [""]  # mono is wider than proportional
    h = 64 + len(shown) * lh + 30
    b = f'<rect width="{W}" height="{h}" rx="14" fill="{bg}"/>'
    b += f'<rect width="{W}" height="40" rx="14" fill="#1b222b"/><rect y="26" width="{W}" height="14" fill="#1b222b"/>'
    for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        b += f'<circle cx="{24+i*20}" cy="20" r="6" fill="{c}"/>'
    b += text(W / 2, 26, tm.get("title", "Terminal"), 13, dim, 600, "middle")
    y = 74
    for l in shown:
        if l.startswith("$ "):
            b += (f'<text x="40" y="{y}" font-family="{e(MONO)}" font-size="{fs}" xml:space="preserve">'
                  f'<tspan fill="{pr}" font-weight="700">$ </tspan><tspan fill="{fg}">{e(l[2:])}</tspan></text>')
        else:
            col = dim if l.startswith("#") else fg
            if l.startswith("✓") or l.startswith("OK"):
                col = "#7ee787"
            b += f'<text x="40" y="{y}" font-family="{e(MONO)}" font-size="{fs}" fill="{col}" xml:space="preserve">{e(l)}</text>'
        y += lh
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" '
            f'aria-label="{e(tm.get("title", "Terminal"))}">{b}</svg>')


def main():
    spec_path = pathlib.Path(sys.argv[1])
    spec = yaml.safe_load(spec_path.read_text())
    out = spec_path.parent
    th = themes(spec.get("colors", {}))
    made = []
    for key, fn in (("banner", banner), ("architecture", architecture), ("flow", flow), ("stats", stats)):
        if key != "banner" and key not in spec:
            continue
        for mode, t in th.items():
            p = out / f"{key}-{mode}.svg"
            p.write_text(fn(spec, t))
            made.append(p.name)
    if "terminal" in spec:
        (out / "terminal.svg").write_text(terminal(spec, th["light"]))
        made.append("terminal.svg")
    print("wrote", ", ".join(made))


if __name__ == "__main__":
    main()
