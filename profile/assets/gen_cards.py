#!/usr/bin/env python3
"""Generate the repo-card SVGs used in profile/README.md.

The description on every card is the repository's own GitHub description,
fetched live from the GitHub API, so card and repo never drift apart. To
change a card's text, change the repo description (`gh repo edit
SKaiNET-developers/<repo> --description "..."`) and re-run this script.

Each entry in CARDS produces cards/<slug>-light.svg and cards/<slug>-dark.svg
and refreshes the alt text of that card in profile/README.md. To add a repo:
append an entry to CARDS, add a linked <picture> block for the new slug to
profile/README.md, and run `python3 gen_cards.py`.

To regenerate only some cards, name their slugs: `python3 gen_cards.py vision audio`.
"""
import html
import json
import os
import re
import sys
import textwrap
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "cards")
README = os.path.join(HERE, "..", "README.md")
ORG = "SKaiNET-developers"
os.makedirs(OUT, exist_ok=True)

FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
EMOJI_FONT = "'Apple Color Emoji', 'Segoe UI Emoji', 'Noto Color Emoji', sans-serif"

THEMES = {
    "light": {"bg": "#ffffff", "border": "#d0d7de", "title": "#1f2328",
              "tag": "#656d76", "desc": "#424a53", "arrow": "#656d76"},
    "dark":  {"bg": "#0d1117", "border": "#30363d", "title": "#e6edf3",
              "tag": "#8b949e", "desc": "#c9d1d9", "arrow": "#8b949e"},
}

W, H = 400, 226
WRAP, MAX_LINES = 46, 4

CARDS = [
    # slug, emoji, repo name, tagline
    ("skainet", "🧠", "SKaiNET", "Core AI engine"),
    ("transformers", "💬", "SKaiNET-transformers", "Language models"),
    ("audio", "🎙️", "SKaiNET-audio", "Audio models"),
    ("vision", "👁️", "SKaiNET-vision", "Computer vision"),
    ("rag", "🔎", "SKaiNET-rag", "Retrieval-augmented generation"),
    ("notebook", "📓", "skainet-notebook", "Experimentation"),
    ("examples", "📱", "SKaiNET-examples", "Practical applications"),
    ("mikrograd", "🎓", "miKrograd", "Education"),
    ("coding-skills", "🤖", "SKaiNET-coding-skills", "AI agent skills"),
    ("cartridge", "📦", "SKaiNET-cartridge", "Model distribution"),
    ("embedded", "⚙️", "SKaiNET-embedded", "Embedded AI"),
    ("iree-tools", "🛠️", "SKaiNET-IREE-tools", "Compiler tooling"),
    ("research", "🔬", "SKaiNET-research", "Research"),
    ("labs", "🌱", "SKaiNET-labs", "Incubator"),
    ("federated-learning", "🤝", "federated-learning", "Distributed training"),
    ("gradienttracer", "🧪", "gradienttracer", "Numerical validation"),
]

# Stand-in text for repos whose GitHub description is still empty. An entry is
# ignored as soon as the repo has a description; set the description on GitHub
# and delete the entry here.
PLACEHOLDERS = {
    "SKaiNET-IREE-tools": "Dockerized IREE tooling for SKaiNET: pinned compiler and runtime images to compile models and cross-build native libraries for Android and Linux ARM64.",
}


def fetch_descriptions() -> dict:
    url = f"https://api.github.com/orgs/{ORG}/repos?type=public&per_page=100"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "gen-cards"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        repos = json.load(resp)
    return {r["name"]: " ".join((r["description"] or "").split()) for r in repos}


TPL = """<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <rect x="1" y="1" width="{iw}" height="{ih}" rx="14" fill="{bg}" stroke="{border}" stroke-width="1.5"/>
  <text x="28" y="52" font-size="28" font-family="{emoji_font}">{emoji}</text>
  <text x="28" y="92" font-family="{font}" font-size="19" font-weight="700" fill="{title_c}">{name} <tspan fill="{arrow}" font-weight="400">↗</tspan></text>
  <text x="28" y="116" font-family="{font}" font-size="14" fill="{tag_c}">{tagline}</text>
  <text x="28" y="142" font-family="{font}" font-size="15" fill="{desc_c}">{desc_tspans}</text>
</svg>
"""


def esc(s: str) -> str:
    return html.escape(s, quote=False)


descriptions = fetch_descriptions()
readme = open(README, encoding="utf-8").read()

only = set(sys.argv[1:])
unknown = only - {card[0] for card in CARDS}
if unknown:
    sys.exit(f"unknown card slug: {', '.join(sorted(unknown))}")

for slug, emoji, name, tagline in CARDS:
    if only and slug not in only:
        continue
    if name not in descriptions:
        sys.exit(f"{name}: not a public repo in {ORG}")
    desc = descriptions[name]
    if not desc:
        if name not in PLACEHOLDERS:
            sys.exit(f"{name}: no GitHub description and no placeholder")
        desc = PLACEHOLDERS[name]
        print(f"NOTE {name}: GitHub description is empty, using placeholder")
    lines = textwrap.wrap(desc, width=WRAP)
    if len(lines) > MAX_LINES:
        sys.exit(f"{name}: description needs {len(lines)} lines, card fits {MAX_LINES}")
    tspans = esc(lines[0])
    for line in lines[1:]:
        tspans += f'<tspan x="28" dy="21">{esc(line)}</tspan>'
    for theme, c in THEMES.items():
        svg = TPL.format(
            W=W, H=H, iw=W - 2, ih=H - 2,
            bg=c["bg"], border=c["border"], title_c=c["title"],
            tag_c=c["tag"], desc_c=c["desc"], arrow=c["arrow"],
            font=FONT, emoji_font=EMOJI_FONT,
            emoji=emoji, name=esc(name), tagline=esc(tagline),
            desc_tspans=tspans,
        )
        with open(os.path.join(OUT, f"{slug}-{theme}.svg"), "w", encoding="utf-8") as f:
            f.write(svg)
    alt = html.escape(f"{name} — {tagline}: {desc}", quote=True)
    pattern = re.compile(r'(cards/' + re.escape(slug) + r'-light\.svg" alt=")[^"]*(")')
    readme, n = pattern.subn(lambda m: m.group(1) + alt + m.group(2), readme)
    if n != 1:
        sys.exit(f"{slug}: expected exactly one card in README.md, found {n}")
    print(f"{name}: {desc}")

with open(README, "w", encoding="utf-8") as f:
    f.write(readme)
