# readme-kit · how to give one repository its README

Goal: a stranger understands the repo in 10 seconds, sees it working, installs it in 2 minutes,
and a beginner can explain its architecture afterwards.

## Rules

1. **Five sections, in this order** (see `TEMPLATE.md`): What it is · Architecture · Screenshots ·
   Install · The architecture in plain words. English first, `中文速览` folded at the end.
2. **Screenshots are the most important part.** Real ones beat drawings:
   - Web app / HTML report / static site → `shot.py` (desktop, plus `--mobile` if it is used on phones).
   - It produces an HTML/PDF/image output → run it on the sample data and screenshot the output.
   - CLI / library → run it for real and put the actual output in `terminal:` of the spec (never invent output).
   - Video tools → a frame from a real render (`ffmpeg -ss 5 -i x.mp4 -frames:v 1 shot.png`).
   - Nothing runs any more → say so in one line and use the architecture image as the hero.
3. **Colours come from the app itself**: read its CSS / tailwind config / theme / logo; `primary` = the
   main brand colour, `accent` = the one highlight colour. No app UI → use the owner palette
   `#0b63ce` + `#ff7a00`. Personal-brand repos (profile, onemorething) → Klein `#002FA7` + `#FFC400`.
4. **Numbers in the stats bars must be real**: counted from the repo (files, lines, tests, steps,
   supported formats, measured timings, stars). Put how they were counted in `source:`.
5. **No AI credit anywhere**: no "Generated with", no "Co-Authored-By", no "built by Claude/ChatGPT".
   Naming Claude Code as a *requirement* of a Claude Code skill is fine. Commit messages end without
   any trailer.
6. **No private data**: no family details, no real candidate data, no tokens, no internal hosts,
   nothing from the employer.
7. Plain words. Every sentence a 15-year-old can follow. Short sentences.

## Steps

```bash
KIT=<workspace>/3-influence/github-profile/readme-kit
mkdir -p docs/readme
cp $KIT/spec.example.yml docs/readme/readme.yml   # fill it in
python3 $KIT/make_assets.py docs/readme/readme.yml
python3 $KIT/shot.py <url-or-file> docs/readme/shot-main.png --title "<host or file name>"
# write README.md from $KIT/TEMPLATE.md, then look at every image before committing
git add README.md docs/readme && git commit -m "docs: rewrite README with architecture, screenshots and install guide"
```

Check: open each SVG/PNG (Read tool or a browser) — no text overflowing boxes, no empty sections,
light and dark both readable.
