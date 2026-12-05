#!/usr/bin/env python3
"""Screenshot a page with headless Chrome and put it in a clean window frame.

Usage:
    python3 shot.py <url-or-html-file> <out.png> [--size 1280x800] [--scale 2]
                    [--wait 4000] [--title "app.example.com"] [--mobile]

--mobile uses 390x844 and a phone frame. Output is a PNG with a transparent
margin and soft shadow, ready for the README "Screenshots" section.
Needs Google Chrome and ImageMagick (magick).
"""
import argparse, pathlib, subprocess, tempfile, shutil

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--size", default="1280x800")
    ap.add_argument("--scale", type=float, default=2)
    ap.add_argument("--wait", type=int, default=4000)
    ap.add_argument("--title", default="")
    ap.add_argument("--mobile", action="store_true")
    ap.add_argument("--raw", action="store_true", help="no frame")
    a = ap.parse_args()

    src, _, frag = a.src.partition("#")
    p = pathlib.Path(src)
    if p.exists():
        src = p.resolve().as_uri()
    w, h = (390, 844) if a.mobile else map(int, a.size.split("x"))
    if a.mobile:
        wrap_page = pathlib.Path(a.out).resolve().parent / ".shot-mobile.html"  # Chrome will not read pages under the system temp folder
        wrap_page.parent.mkdir(parents=True, exist_ok=True)
        wrap_page.write_text(f'<html><body style="margin:0;background:#fff"><iframe src="{src}#{frag}" '
                             f'style="width:{w}px;height:{h}px;border:0;display:block"></iframe></body></html>'.replace("#\"", "\""))
        src, frag, p = wrap_page.as_uri(), "", wrap_page
        w_win = 600
    else:
        w_win = w
    s = a.scale
    tmp = pathlib.Path(tempfile.mkdtemp())
    raw = tmp / "raw.png"
    prof = tmp / "profile"
    base = [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={prof}",
            f"--virtual-time-budget={a.wait}"]
    y = 0
    if frag:
        # headless Chrome ignores #anchors in screenshots: ask the page where the anchor is,
        # then shoot a tall window and crop from there
        probe = src + "#" + frag
        if p.exists():
            page = p.resolve().with_name(f".shot-{p.name}")
            page.write_text(p.read_text() + f"<script>addEventListener('load',()=>{{const e=document.getElementById('{frag}');"
                            "document.body.setAttribute('data-shot-y',e?Math.round(e.getBoundingClientRect().top+scrollY):0)})</script>")
            probe = page.as_uri()
        dom = subprocess.run(base + [f"--window-size={w_win},{h}", "--dump-dom", probe], capture_output=True, text=True).stdout
        if p.exists():
            page.unlink()
        import re
        m = re.search(r'data-shot-y="(\d+)"', dom)
        y = max(0, int(m.group(1)) - 16) if m else 0
    # window height = viewport height (100vh pages stay centred); taller only when cropping at an anchor
    run(base + [f"--force-device-scale-factor={s}", f"--window-size={w_win},{y + h if y else h}", f"--screenshot={raw}", src])
    run(["magick", raw, "-alpha", "set", "-background", "white", "-extent", f"{int(w_win*s)}x{int((y+h)*s)}",
         "-crop", f"{int(w*s)}x{int(h*s)}+0+{int(y*s)}", "+repage", raw])
    if a.mobile:
        wrap_page.unlink(missing_ok=True)
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.raw:
        shutil.move(raw, out)
        return
    W, H = int(w * s), int(h * s)
    r = int(14 * s)
    if a.mobile:
        r = int(40 * s)
        bez = int(12 * s)
        body = tmp / "body.png"
        # round the screen, then put it in a dark phone body
        run(["magick", raw, "-alpha", "set", "(", "-size", f"{W}x{H}", "xc:none", "-fill", "white", "-draw",
             f"roundrectangle 0,0 {W-1},{H-1} {r},{r}", ")", "-compose", "DstIn", "-composite", tmp / "screen.png"])
        run(["magick", "-size", f"{W+2*bez}x{H+2*bez}", "xc:none", "-fill", "#111418", "-draw",
             f"roundrectangle 0,0 {W+2*bez-1},{H+2*bez-1} {r+bez},{r+bez}", tmp / "screen.png",
             "-geometry", f"+{bez}+{bez}", "-composite", body])
        framed = body
    else:
        bar = int(36 * s)
        framed = tmp / "framed.png"
        cmd = ["magick", "-size", f"{W}x{H+bar}", "xc:#eef0f3", raw, "-geometry", f"+0+{bar}", "-composite"]
        for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
            cx = int((18 + i * 20) * s)
            cmd += ["-fill", c, "-draw", f"circle {cx},{bar//2} {cx+int(5*s)},{bar//2}"]
        if a.title:
            cmd += ["-fill", "#6b7280", "-font", "Helvetica", "-pointsize", str(int(13 * s)), "-gravity", "North",
                    "-annotate", f"+0+{int(10*s)}", a.title, "-gravity", "NorthWest"]
        cmd += [tmp / "bar.png"]
        run(cmd)
        run(["magick", tmp / "bar.png", "(", "-size", f"{W}x{H+bar}", "xc:none", "-fill", "white", "-draw",
             f"roundrectangle 0,0 {W-1},{H+bar-1} {r},{r}", ")", "-compose", "DstIn", "-composite", framed])
    # soft shadow + transparent margin
    run(["magick", framed, "(", "+clone", "-background", "#00000055", "-shadow", f"60x{int(12*s)}+0+{int(8*s)}", ")",
         "+swap", "-background", "none", "-layers", "merge", "+repage", "-resize", "2000x>", "-depth", "8", "-strip",
         "-define", "png:compression-level=9", out])
    shutil.rmtree(tmp, ignore_errors=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
