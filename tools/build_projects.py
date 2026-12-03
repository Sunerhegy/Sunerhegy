"""Builds the project cards + stats strip of the profile and rewrites the README section between the markers.

Sources (merged):
  1. projects/planned.yml               – categories, stats and planned projects ("coming soon")
  2. every public repo of the account   – its own .sunerhegy/project.yml + live data (stars, language, release …)

Run locally:  python tools/build_projects.py      (GitHub Action runs it daily and after pushes)
"""
from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
USER = os.environ.get("PROFILE_USER", "Sunerhegy")
CARDS = ROOT / "assets" / "cards"
README = ROOT / "README.md"
START, END = "<!-- PROJECTS:START -->", "<!-- PROJECTS:END -->"
SANS = "'Segoe UI','Segoe UI Variable Display',Inter,'Helvetica Neue',Helvetica,Arial,sans-serif"

STATUS_STYLE = {
    "soon": ("COMING SOON", "#58a6ff"),
    "active": ("ACTIVE", "#3fb950"),
    "beta": ("BETA", "#d29922"),
    "experimental": ("EXPERIMENTAL", "#a371f7"),
    "paused": ("PAUSED", "#8b949e"),
    "archived": ("ARCHIVED", "#8b949e"),
}
LANG_COLOR = {"Python": "#3572A5", "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "C#": "#178600",
              "PowerShell": "#012456", "HTML": "#e34c26", "C++": "#f34b7d", "Go": "#00ADD8", "Rust": "#dea584"}


# --------------------------------------------------------------------------- GitHub API
def api(path: str):
    req = urllib.request.Request(f"https://api.github.com{path}", headers={
        "Accept": "application/vnd.github+json", "User-Agent": "profile-builder"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def live_projects() -> dict[str, dict]:
    repos = api(f"/users/{USER}/repos?per_page=100&type=owner&sort=pushed") or []
    out = {}
    for r in repos:
        if r["fork"] or r["private"] or r["name"].lower() == USER.lower():
            continue
        card = {}
        f = api(f"/repos/{USER}/{r['name']}/contents/.sunerhegy/project.yml")
        if f and f.get("content"):
            try:
                card = yaml.safe_load(base64.b64decode(f["content"]).decode("utf-8")) or {}
            except yaml.YAMLError:
                card = {}
        rel = api(f"/repos/{USER}/{r['name']}/releases/latest")
        card.setdefault("name", r["name"].replace("-", " ").title())
        card.setdefault("tagline", r.get("description") or "")
        card.setdefault("category", "other")
        card.setdefault("emoji", "📦")
        card.setdefault("status", "archived" if r.get("archived") else "active")
        card.update({
            "slug": r["name"], "url": r["html_url"], "live": True,
            "stars": r.get("stargazers_count", 0), "language": r.get("language") or "",
            "pushed": r.get("pushed_at"), "release": (rel or {}).get("tag_name", ""),
        })
        out[r["name"].lower()] = card
    return out


# --------------------------------------------------------------------------- helpers
def wrap(text: str, width: int, lines: int) -> list[str]:
    words, out, cur = str(text).split(), [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= width:
            cur = f"{cur} {w}".strip()
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1][: width - 1].rstrip() + "…"
    return out


def ago(iso: str | None) -> str:
    if not iso:
        return ""
    d = datetime.now(timezone.utc) - datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if d.days >= 30:
        return f"{d.days // 30} mo ago"
    if d.days >= 1:
        return f"{d.days} d ago"
    h = d.seconds // 3600
    return f"{h} h ago" if h else "just now"


# --------------------------------------------------------------------------- SVG
def card_svg(p: dict) -> str:
    W, H = 440, 232
    key = "soon" if not p.get("live") else str(p.get("status", "active"))
    label, col = STATUS_STYLE.get(key, STATUS_STYLE["active"])
    pill_w = 30 + len(label) * 7.6
    tag = wrap(p.get("tagline", ""), 56, 2)
    hl = [wrap(h, 60, 1)[0] for h in (p.get("highlights") or [])[:3] if str(h).strip()]
    rows = []
    for i, line in enumerate(tag):
        rows.append(f'<text x="26" y="{88 + i * 19}" font-size="14" fill="#e6edf3">{escape(line)}</text>')
    for i, h in enumerate(hl):
        y = 140 + i * 19
        rows.append(f'<text x="26" y="{y}" font-size="12.5" fill="#3ee8ff">▸</text>'
                    f'<text x="40" y="{y}" font-size="12.5" fill="#8b949e">{escape(h)}</text>')
    foot = []
    if p.get("live"):
        x = 26
        if p.get("language"):
            foot.append(f'<circle cx="{x + 5}" cy="{H - 21}" r="5" fill="{LANG_COLOR.get(p["language"], "#8b949e")}"/>'
                        f'<text x="{x + 15}" y="{H - 17}" font-size="12" fill="#8b949e">{escape(p["language"])}</text>')
            x += 26 + len(p["language"]) * 7
        foot.append(f'<text x="{x}" y="{H - 17}" font-size="12" fill="#8b949e">★ {p.get("stars", 0)}</text>')
        x += 46
        if p.get("pushed"):
            foot.append(f'<text x="{x}" y="{H - 17}" font-size="12" fill="#8b949e">updated {ago(p["pushed"])}</text>')
        if p.get("release"):
            foot.append(f'<text x="{W - 24}" y="{H - 17}" text-anchor="end" font-size="12" font-weight="700" fill="#58a6ff">{escape(p["release"])}</text>')
    else:
        tech = " · ".join(str(t) for t in (p.get("tech") or [])[:5])
        foot.append(f'<text x="26" y="{H - 17}" font-size="12" fill="#6e7681">{escape(tech)}</text>')
        foot.append(f'<text x="{W - 24}" y="{H - 17}" text-anchor="end" font-size="12" fill="#58a6ff">in preparation</text>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(p.get('name', ''))}">
  <defs>
    <linearGradient id="e" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3ee8ff"/><stop offset=".5" stop-color="#2f81f7"/><stop offset="1" stop-color="#a371f7"/></linearGradient>
    <linearGradient id="t" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3ee8ff"/><stop offset="1" stop-color="#c38bff"/></linearGradient>
    <radialGradient id="g" cx="100%" cy="0%" r="80%"><stop offset="0" stop-color="#7b3fe4" stop-opacity=".28"/><stop offset="1" stop-color="#7b3fe4" stop-opacity="0"/></radialGradient>
  </defs>
  <style>text {{ font-family: {SANS}; }} .pulse {{ animation: p 2.4s ease-in-out infinite; }} @keyframes p {{ 0%,100% {{ opacity: 1 }} 50% {{ opacity: .35 }} }}</style>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="#0b0f17" stroke="url(#e)" stroke-opacity=".55" stroke-width="1.5"/>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="url(#g)"/>
  <text x="24" y="52" font-size="30">{escape(str(p.get('emoji', '📦')))}</text>
  <text x="68" y="47" font-size="20" font-weight="800" fill="url(#t)">{escape(wrap(p.get('name', ''), 24, 1)[0])}</text>
  <g><rect x="{W - 22 - pill_w:.0f}" y="28" width="{pill_w:.0f}" height="22" rx="11" fill="{col}" fill-opacity=".12" stroke="{col}" stroke-opacity=".7"/>
     <circle class="pulse" cx="{W - 22 - pill_w + 11:.0f}" cy="39" r="3.5" fill="{col}"/>
     <text x="{W - 22 - pill_w / 2 + 7:.0f}" y="43.5" text-anchor="middle" font-size="10.5" font-weight="800" letter-spacing="1.1" fill="{col}">{label}</text></g>
  <line x1="24" y1="64" x2="{W - 24}" y2="64" stroke="url(#e)" stroke-opacity=".25"/>
  {''.join(rows)}
  <line x1="24" y1="{H - 40}" x2="{W - 24}" y2="{H - 40}" stroke="#30363d" stroke-opacity=".8"/>
  {''.join(foot)}
</svg>
"""


def stats_svg(stats: list[dict]) -> str:
    W, H = 1000, 130
    n = max(len(stats), 1)
    cw = W / n
    cells = []
    for i, s in enumerate(stats):
        cx = cw * i + cw / 2
        cells.append(
            f'<g class="r" style="animation-delay:{0.12 * i:.2f}s">'
            f'<text x="{cx:.0f}" y="66" text-anchor="middle" font-size="44" font-weight="800" fill="url(#t)">{escape(str(s["value"]))}</text>'
            f'<text x="{cx:.0f}" y="96" text-anchor="middle" font-size="13" font-weight="700" letter-spacing="1.6" fill="#8b949e">{escape(str(s["label"]).upper())}</text></g>')
        if i:
            cells.append(f'<line x1="{cw * i:.0f}" y1="34" x2="{cw * i:.0f}" y2="100" stroke="url(#e)" stroke-opacity=".35"/>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Key numbers">
  <defs>
    <linearGradient id="e" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3ee8ff"/><stop offset=".5" stop-color="#2f81f7"/><stop offset="1" stop-color="#a371f7"/></linearGradient>
    <linearGradient id="t" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3ee8ff"/><stop offset="1" stop-color="#c38bff"/></linearGradient>
  </defs>
  <style>text {{ font-family: {SANS}; }} .r {{ opacity: 0; animation: r .8s cubic-bezier(.2,.8,.2,1) forwards; }} @keyframes r {{ from {{ opacity: 0; transform: translateY(10px) }} to {{ opacity: 1; transform: none }} }}</style>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="#0b0f17" stroke="url(#e)" stroke-opacity=".45" stroke-width="1.5"/>
  {''.join(cells)}
</svg>
"""


# --------------------------------------------------------------------------- main
def main() -> None:
    cfg = yaml.safe_load((ROOT / "projects" / "planned.yml").read_text(encoding="utf-8"))
    try:
        live = live_projects()
    except Exception as e:  # network trouble must never break the profile
        print("live data unavailable:", e)
        live = {}
    merged: dict[str, dict] = {}
    for p in cfg.get("projects", []):
        merged[p["slug"].lower()] = dict(p)
    for slug, p in live.items():
        base = merged.get(slug, {})
        merged[slug] = {**base, **p, "order": p.get("order", base.get("order", 99))}

    CARDS.mkdir(parents=True, exist_ok=True)
    for old in CARDS.glob("*.svg"):
        if old.stem not in merged:
            old.unlink()
    for slug, p in merged.items():
        (CARDS / f"{slug}.svg").write_text(card_svg(p), encoding="utf-8", newline="\n")
    (ROOT / "assets" / "stats.svg").write_text(stats_svg(cfg.get("stats", [])), encoding="utf-8", newline="\n")

    parts = []
    for cat in cfg.get("categories", []):
        items = sorted((p for p in merged.values() if p.get("category", "other") == cat["id"]),
                       key=lambda p: (not p.get("live"), p.get("order", 99), p.get("name", "")))
        if not items:
            continue
        parts.append(f"### {cat['title']}\n")
        for i in range(0, len(items), 2):
            row = []
            for p in items[i:i + 2]:
                href = p.get("url") or f"https://github.com/{USER}?tab=repositories"
                row.append(f'<a href="{href}"><img src="./assets/cards/{p["slug"].lower()}.svg" width="48%" alt="{escape(p.get("name", ""))}" /></a>')
            parts.append('<p align="center">\n  ' + "\n  ".join(row) + "\n</p>\n")
    n_live = sum(1 for p in merged.values() if p.get("live"))
    parts.append(f"<sub>{n_live} of {len(merged)} projects public · cards rebuild automatically from each repo · "
                 f"⭐ star or follow to catch the releases</sub>\n")
    section = f"{START}\n" + "\n".join(parts) + f"{END}"

    text = README.read_text(encoding="utf-8")
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: section, text, flags=re.S)
    if new != text:
        README.write_text(new, encoding="utf-8", newline="\n")
    print(f"cards: {len(merged)} ({n_live} live)")


if __name__ == "__main__":
    main()
