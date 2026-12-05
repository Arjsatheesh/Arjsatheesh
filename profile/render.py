#!/usr/bin/env python3
"""
Animated GitHub Profile README SVG Card Generator.
Generates 12 GitHub-sandbox-safe animated SVG cards (no JS, subsetted base64 WOFF fonts,
hmtx-measured typography, Simple Icons vector paths, SMIL + CSS keyframes,
prefers-reduced-motion & STATIC=1 support) into profile/cards/.
"""

from __future__ import annotations

import base64
import datetime as dt
import html
import io
import json
import math
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from fontTools.subset import Options as SubsetOptions
from fontTools.subset import Subsetter
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

# ==============================================================================
# Configuration & Palette
# ==============================================================================

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
CARDS_DIR = ROOT / "cards"
FONTS_DIR = ROOT / "fonts"
ICONS_PATH = ROOT / "icons.json"

STATIC = os.environ.get("STATIC", "0").strip() == "1"
USERNAME = os.environ.get("GITHUB_USERNAME", "Arjsatheesh").strip() or "Arjsatheesh"
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""

# Palette (strictly charcoal + warm tangerine/butter/sage/blush; no purple/cyan neon)
C_BG = "#0F1012"
C_BORDER = "#26292E"
C_TEXT = "#F3EEE6"
C_MUTED = "#A29C94"
C_TANGERINE = "#FF8A3D"
C_BUTTER = "#FFD45C"
C_SAGE = "#8FD694"
C_BLUSH = "#FF9EB1"
HEAT_SCALE = ["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"]

PROFILE_CONFIG: dict[str, Any] = {
    "name": "Arjun Satheesh",
    "username": USERNAME,
    "roles": [
        "IT Support & Network Tech",
        "Full-Stack Web Builder",
        "Logistics & Branch Ops",
        "Hardware & Linux Solver",
    ],
    "college": "Musaliar College (KTU) · B.Tech CSE 2022–2025",
    "location": "Sharjah, UAE · Available Immediately",
    "learning": "CompTIA Network+ & Cloud Infrastructure",
    "status": "Open to UAE IT & Ops roles",
    "email": "arjunkrishnagudy1@gmail.com",
    "linkedin": "https://www.linkedin.com/in/arjunn-satheesh",
    "portfolio": "https://arjsatheesh.github.io/arjunsatheesh.github.io/",
    "platforms": [
        {
            "name": "LeetCode",
            "slug": "leetcode",
            "color": C_TANGERINE,
            "handle": "@Arjsatheesh",
            "count": "120+",
            "metric": "DSA & SQL (Sample)",
            "pct": 0.62,
            "url": "https://leetcode.com/",
        },
        {
            "name": "CodeChef",
            "slug": "codechef",
            "color": C_BLUSH,
            "handle": "2★ Coder",
            "count": "1480",
            "metric": "Contest Rating (Sample)",
            "pct": 0.54,
            "url": "https://www.codechef.com/",
        },
        {
            "name": "GeeksforGeeks",
            "slug": "geeksforgeeks",
            "color": C_SAGE,
            "handle": "@arjsatheesh",
            "count": "185",
            "metric": "Problems Solved (Sample)",
            "pct": 0.68,
            "url": "https://www.geeksforgeeks.org/",
        },
        {
            "name": "HackerRank",
            "slug": "hackerrank",
            "color": C_BUTTER,
            "handle": "5★ Python/SQL",
            "count": "420",
            "metric": "Skill Points (Sample)",
            "pct": 0.78,
            "url": "https://www.hackerrank.com/",
        },
    ],
        "projects": [
        {
            "name": "RoadGuard Pro",
            "desc1": "24/7 roadside help with SOS dispatch",
            "desc2": "and live OpenStreetMap tracking.",
            "lang": "TypeScript",
            "tech": ["nextdotjs", "typescript", "tailwindcss", "leaflet"],
            "color": C_TANGERINE,
            "url": "https://github.com/Arjsatheesh/roadguard-pro",
        },
        {
            "name": "reelmood",
            "desc1": "Mood-based movie matcher across",
            "desc2": "4 languages via Cloudflare Worker.",
            "lang": "JavaScript",
            "tech": ["javascript", "cloudflareworkers", "html5", "css"],
            "color": C_BLUSH,
            "url": "https://github.com/Arjsatheesh/reelmood",
        },
        {
            "name": "Grade-Vision-AI",
            "desc1": "Descriptive answer-sheet grading",
            "desc2": "using OCR and NLP similarity.",
            "lang": "Python",
            "tech": ["python", "pytorch", "javascript", "html5"],
            "color": C_SAGE,
            "url": "https://github.com/Arjsatheesh/Grade-Vision-AI",
        },
        {
            "name": "Portfolio Web",
            "desc1": "Dark glassmorphic portfolio with",
            "desc2": "a rotatable 3D WebGL Bitmoji.",
            "lang": "JavaScript",
            "tech": ["threedotjs", "javascript", "html5", "css"],
            "color": C_BUTTER,
            "url": "https://github.com/Arjsatheesh/arjunsatheesh.github.io",
        },
    ],
    "chat": [
        ("q", "Who are you and what are you focused on right now?"),
        ("a", "I'm Arjun Satheesh — B.Tech CSE + Hardware Diploma grad in Sharjah, UAE."),
        ("q", "What kind of roles are you targeting?"),
        ("a", "IT Support, Network Technician, Logistics Ops, and Full-Stack Web."),
        ("q", "What real-world operations experience do you bring?"),
        ("a", "1+ yr at DTDC Express handling workstation LAN/DHCP triage & dispatch."),
        ("q", "What are you sharpening this month?"),
        ("a", "CompTIA Network+, Linux automation, and shipping fast TypeScript apps."),
    ],
    "links": [
        {"label": "Email", "slug": "gmail", "url": "mailto:arjunkrishnagudy1@gmail.com", "accent": C_TANGERINE},
        {"label": "LinkedIn", "slug": "linkedin", "url": "https://www.linkedin.com/in/arjunn-satheesh", "accent": C_BUTTER},
        {"label": "GitHub", "slug": "github", "url": f"https://github.com/{USERNAME}", "accent": C_SAGE},
        {"label": "LeetCode", "slug": "leetcode", "url": "https://leetcode.com/", "accent": C_BLUSH},
        {"label": "CodeChef", "slug": "codechef", "url": "https://www.codechef.com/", "accent": C_TANGERINE},
        {"label": "GFG", "slug": "geeksforgeeks", "url": "https://www.geeksforgeeks.org/", "accent": C_SAGE},
        {"label": "HackerRank", "slug": "hackerrank", "url": "https://www.hackerrank.com/", "accent": C_BUTTER},
    ],
}

TECH_RINGS = [
    {
        "title": "FRONTEND & UI",
        "color": C_TANGERINE,
        "dir": 1,
        "dur": 26,
        "tools": [
            "html5", "css", "javascript", "typescript", "react", "nextdotjs",
            "angular", "tailwindcss", "vite", "figma", "bootstrap", "threedotjs",
        ],
    },
    {
        "title": "BACKEND, DATA & AI",
        "color": C_BUTTER,
        "dir": -1,
        "dur": 30,
        "tools": [
            "python", "nodedotjs", "php", "mysql", "postgresql", "mongodb",
            "firebase", "sqlite", "fastapi", "express", "graphql", "pytorch",
        ],
    },
    {
        "title": "IT, CLOUD & EMBEDDED",
        "color": C_SAGE,
        "dir": 1,
        "dur": 34,
        "tools": [
            "linux", "ubuntu", "git", "github", "docker", "cloudflare",
            "cloudflareworkers", "nginx", "arduino", "cplusplus", "c", "vercel",
        ],
    },
]

# ==============================================================================
# XML & Font Utilities (hmtx measurement + fontTools subsetting)
# ==============================================================================


def esc(text: Any) -> str:
    return html.escape(str(text), quote=True)


def load_icons() -> dict[str, dict[str, str]]:
    with open(ICONS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


ICONS = load_icons()

FONT_SPECS = {
    "bricolage-500": ("Bricolage Grotesque", 500, FONTS_DIR / "BricolageGrotesque-Medium.woff"),
    "bricolage-700": ("Bricolage Grotesque", 700, FONTS_DIR / "BricolageGrotesque-Bold.woff"),
    "bricolage-800": ("Bricolage Grotesque", 800, FONTS_DIR / "BricolageGrotesque-ExtraBold.woff"),
    "mono-400": ("Fragment Mono", 400, FONTS_DIR / "FragmentMono-Regular.woff"),
}


class FontManager:
    def __init__(self) -> None:
        self.fonts: dict[str, TTFont] = {}
        self.cmaps: dict[str, dict[int, str]] = {}
        self.hmtx: dict[str, dict[str, tuple[int, int]]] = {}
        self.upem: dict[str, int] = {}
        for key, (_, _, path) in FONT_SPECS.items():
            tt = TTFont(path)
            self.fonts[key] = tt
            self.cmaps[key] = tt.getBestCmap() or {}
            self.hmtx[key] = tt["hmtx"].metrics
            self.upem[key] = tt["head"].unitsPerEm

    def measure(self, text: str, font_key: str, size_px: float) -> float:
        cmap = self.cmaps[font_key]
        hmtx = self.hmtx[font_key]
        upem = self.upem[font_key]
        total = 0.0
        for ch in text:
            gname = cmap.get(ord(ch))
            if gname and gname in hmtx:
                total += hmtx[gname][0]
            else:
                total += upem * 0.55
        return (total / upem) * size_px

    def wrap_text(self, text: str, font_key: str, size_px: float, max_width: float) -> list[str]:
        words = text.split(" ")
        lines: list[str] = []
        cur = ""
        for w in words:
            cand = w if not cur else f"{cur} {w}"
            if self.measure(cand, font_key, size_px) <= max_width or not cur:
                cur = cand
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines

    def build_font_css(self, used_chars: dict[str, set[str]]) -> str:
        rules: list[str] = []
        for key, chars in used_chars.items():
            if not chars:
                continue
            family, weight, path = FONT_SPECS[key]
            text = "".join(sorted(chars | {" ", ".", "-", ":"}))
            tt = TTFont(path)
            opts = SubsetOptions()
            opts.layout_features = ["*"]
            opts.hinting = False
            opts.desubroutinize = True
            subsetter = Subsetter(opts)
            subsetter.populate(text=text)
            subsetter.subset(tt)
            tt.flavor = "woff"
            buf = io.BytesIO()
            tt.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            rules.append(
                f"@font-face{{font-family:'{family}';font-weight:{weight};"
                f"font-style:normal;src:url('data:font/woff;base64,{b64}') format('woff');}}"
            )
        return "\n".join(rules)


FM = FontManager()


class CardTextTracker:
    def __init__(self) -> None:
        self.used: dict[str, set[str]] = {k: set() for k in FONT_SPECS}

    def track(self, text: str, font_key: str) -> str:
        self.used[font_key].update(str(text))
        return esc(text)

    def font_css(self) -> str:
        return FM.build_font_css(self.used)


# ==============================================================================
# Color & SVG Helpers
# ==============================================================================


def hex_to_rgb(hx: str) -> tuple[int, int, int]:
    hx = hx.lstrip("#")
    if len(hx) == 3:
        hx = "".join(c * 2 for c in hx)
    return int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0, min(255, r)):02X}{max(0, min(255, g)):02X}{max(0, min(255, b)):02X}"


def adjust_luminance(hx: str, factor: float) -> str:
    r, g, b = hex_to_rgb(hx)
    return rgb_to_hex(int(r * factor), int(g * factor), int(b * factor))


def safe_brand_color_on_cream(hx: str) -> str:
    """Darken very light brand colours so they stay legible on glossy cream 3D balls."""
    r, g, b = hex_to_rgb(hx)
    luma = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    if luma > 0.68:
        scale = 0.52 / max(luma, 0.01)
        return rgb_to_hex(int(r * scale), int(g * scale), int(b * scale))
    return f"#{hx.lstrip('#').upper()}"


def neutralize_neon(hx: str, idx: int = 0) -> str:
    """Avoid purple or cyan neon per design spec; map to warm portfolio tones."""
    r, g, b = hex_to_rgb(hx)
    is_purple = r > 80 and b > 120 and g < 110
    is_cyan = b > 170 and g > 170 and r < 110
    if is_purple or is_cyan:
        palette = [C_TANGERINE, C_BUTTER, C_SAGE, C_BLUSH, "#E3A857"]
        return palette[idx % len(palette)]
    return f"#{hx.lstrip('#').upper()}"


def heat_color(count: int, max_count: int) -> str:
    if count <= 0:
        return HEAT_SCALE[0]
    ratio = count / max(max_count, 1)
    if ratio < 0.2:
        return HEAT_SCALE[1]
    if ratio < 0.4:
        return HEAT_SCALE[2]
    if ratio < 0.65:
        return HEAT_SCALE[3]
    if ratio < 0.85:
        return HEAT_SCALE[4]
    return HEAT_SCALE[5]


def icon_path_el(slug: str, x: float, y: float, size: float, fill: str) -> str:
    ic = ICONS.get(slug) or ICONS["github"]
    scale = size / 24.0
    return (
        f'<g transform="translate({x:.2f},{y:.2f}) scale({scale:.4f})">'
        f'<path d="{esc(ic["path"])}" fill="{esc(fill)}"/></g>'
    )


def anim_wrap(tag_attrs: str) -> str:
    return "" if STATIC else tag_attrs


def svg_shell(
    width: int,
    height: int,
    tracker: CardTextTracker,
    extra_css: str,
    defs: str,
    body: str,
    title: str,
) -> str:
    font_css = tracker.font_css()
    rm_css = (
        "@media (prefers-reduced-motion: reduce){"
        "*{animation:none !important;transition:none !important;}"
        "}"
    )
    if STATIC:
        extra_css = ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">\n'
        f"<title>{esc(title)}</title>\n"
        f"<defs>\n{defs}\n</defs>\n"
        f"<style>\n{font_css}\n"
        f".f-med{{font-family:'Bricolage Grotesque',sans-serif;font-weight:500;}}\n"
        f".f-bold{{font-family:'Bricolage Grotesque',sans-serif;font-weight:700;}}\n"
        f".f-xbold{{font-family:'Bricolage Grotesque',sans-serif;font-weight:800;}}\n"
        f".f-mono{{font-family:'Fragment Mono',monospace;font-weight:400;}}\n"
        f"{extra_css}\n{rm_css}\n"
        f"</style>\n"
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="18" '
        f'fill="{C_BG}" stroke="{C_BORDER}" stroke-width="1"/>\n'
        f"{body}\n"
        f"</svg>\n"
    )


# ==============================================================================
# GitHub GraphQL + Scraper + Avatar + Sample Fallback
# ==============================================================================


def generate_sample_calendar() -> list[dict[str, Any]]:
    today = dt.date.today()
    start = today - dt.timedelta(days=370)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)  # Sunday start
    weeks: list[dict[str, Any]] = []
    cur = start
    for w in range(53):
        days = []
        for d in range(7):
            if cur > today:
                cnt = 0
            else:
                seed = (w * 13 + d * 7 + cur.day) % 19
                cnt = 0 if seed < 7 else (seed - 6)
            days.append({"date": cur.isoformat(), "contributionCount": cnt, "weekday": d})
            cur += dt.timedelta(days=1)
        weeks.append({"contributionDays": days})
    return weeks


def fetch_github_data(username: str) -> dict[str, Any]:
    sample = {
        "is_sample": True,
        "name": PROFILE_CONFIG["name"],
        "login": username,
        "created_at": "2022-09-25T03:02:15Z",
        "years": 4,
        "followers": 18,
        "stars": 24,
        "repos": 12,
        "contributed_to": 4,
        "commits": 386,
        "prs": 28,
        "issues": 14,
        "total_contributions": 442,
        "weeks": generate_sample_calendar(),
        "languages": [
            {"name": "TypeScript", "bytes": 298076, "color": C_TANGERINE},
            {"name": "JavaScript", "bytes": 131925, "color": C_BUTTER},
            {"name": "CSS", "bytes": 94387, "color": C_BLUSH},
            {"name": "HTML", "bytes": 44898, "color": C_SAGE},
            {"name": "Python", "bytes": 25316, "color": "#E3A857"},
        ],
    }

    if not GITHUB_TOKEN:
        return sample

    query = """
    query($u: String!) {
      user(login: $u) {
        name
        login
        createdAt
        followers { totalCount }
        repositories(first: 50, ownerAffiliations: OWNER, isFork: false) {
          totalCount
          nodes {
            name
            stargazerCount
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name color }
              }
            }
          }
        }
        repositoriesContributedTo(first: 10, contributionTypes: [COMMIT, PULL_REQUEST]) {
          totalCount
        }
        pullRequests { totalCount }
        issues { totalCount }
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          restrictedContributionsCount
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
                date
                weekday
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"u": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "arjun-profile-card-renderer",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        u = raw.get("data", {}).get("user")
        if not u:
            return sample
    except Exception:
        return sample

    created = dt.datetime.fromisoformat(u["createdAt"].replace("Z", "+00:00"))
    years = max(1, round((dt.datetime.now(dt.timezone.utc) - created).days / 365.25))
    repos_nodes = u["repositories"]["nodes"]
    stars = sum(r.get("stargazerCount", 0) for r in repos_nodes)

    lang_bytes: dict[str, dict[str, Any]] = {}
    for r in repos_nodes:
        for edge in r.get("languages", {}).get("edges", []):
            lname = edge["node"]["name"]
            lcolor = edge["node"].get("color") or C_TANGERINE
            if lname not in lang_bytes:
                lang_bytes[lname] = {"name": lname, "bytes": 0, "color": lcolor}
            lang_bytes[lname]["bytes"] += edge["size"]

    sorted_langs = sorted(lang_bytes.values(), key=lambda x: x["bytes"], reverse=True)[:5]
    palette_cycle = [C_TANGERINE, C_BUTTER, C_SAGE, C_BLUSH, "#E3A857"]
    for i, item in enumerate(sorted_langs):
        item["color"] = palette_cycle[i % len(palette_cycle)]
    if not sorted_langs:
        sorted_langs = sample["languages"]

    cc = u["contributionsCollection"]
    cal = cc["contributionCalendar"]
    return {
        "is_sample": False,
        "name": u.get("name") or PROFILE_CONFIG["name"],
        "login": u["login"],
        "created_at": u["createdAt"],
        "years": years,
        "followers": u["followers"]["totalCount"],
        "stars": stars,
        "repos": u["repositories"]["totalCount"],
        "contributed_to": u["repositoriesContributedTo"]["totalCount"],
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": max(u["pullRequests"]["totalCount"], cc["totalPullRequestContributions"]),
        "issues": max(u["issues"]["totalCount"], cc["totalIssueContributions"]),
        "total_contributions": cal["totalContributions"],
        "weeks": cal["weeks"],
        "languages": sorted_langs,
    }


def fetch_achievements(username: str) -> tuple[list[dict[str, str]], bool]:
    sample = [
        {"title": "Pull Shark", "tier": "x2", "glyph": "shark", "color": C_TANGERINE},
        {"title": "Quickdraw", "tier": "x1", "glyph": "bolt", "color": C_BUTTER},
        {"title": "YOLO", "tier": "x1", "glyph": "dice", "color": C_SAGE},
        {"title": "Starstruck", "tier": "x3", "glyph": "star", "color": C_BLUSH},
        {"title": "Pair Extraordinaire", "tier": "x2", "glyph": "pair", "color": C_TANGERINE},
    ]
    url = f"https://github.com/{username}?tab=achievements"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; ProfileCardBot/1.0)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            page = resp.read().decode("utf-8", errors="ignore")
        # Parse achievement card titles & tier badges (e.g., data-hovercard-type="achievement" or badge alt)
        matches = re.findall(
            r'alt="Achievement:\s*([^"]+)"[^>]*>.*?(?:class="[^"]*achievement-tier-label[^"]*"[^>]*>\s*(x\d+))?',
            page,
            flags=re.S | re.I,
        )
        if not matches:
            return sample, True
        glyph_map = {
            "pull shark": ("shark", C_TANGERINE),
            "quickdraw": ("bolt", C_BUTTER),
            "yolo": ("dice", C_SAGE),
            "starstruck": ("star", C_BLUSH),
            "pair extraordinaire": ("pair", C_TANGERINE),
            "arctic code vault contributor": ("snowflake", C_SAGE),
            "galaxy brain": ("brain", C_BUTTER),
            "heart on your sleeve": ("heart", C_BLUSH),
        }
        parsed: list[dict[str, str]] = []
        seen = set()
        for title, tier in matches:
            t_clean = title.strip()
            if t_clean.lower() in seen:
                continue
            seen.add(t_clean.lower())
            glyph, color = glyph_map.get(t_clean.lower(), ("star", C_TANGERINE))
            parsed.append({"title": t_clean, "tier": tier or "x1", "glyph": glyph, "color": color})
        return (parsed[:5] if parsed else sample), False
    except Exception:
        return sample, True


def fetch_avatar_image(username: str) -> Image.Image:
    local_avatar = ROOT / "avatar.jpg"
    if local_avatar.exists():
        try:
            return Image.open(local_avatar).convert("RGB").resize((240, 240), Image.Resampling.LANCZOS)
        except Exception:
            pass

    urls = [
        f"https://avatars.githubusercontent.com/{username}?size=320",
        f"https://github.com/{username}.png?size=320",
    ]
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = resp.read()
            im = Image.open(io.BytesIO(data)).convert("RGB")
            return im.resize((240, 240), Image.Resampling.LANCZOS)
        except Exception:
            continue

    # Clean procedural warm fallback avatar
    im = Image.new("RGB", (240, 240), (24, 24, 28))
    dr = ImageDraw.Draw(im)
    dr.ellipse((28, 28, 212, 212), fill=(255, 138, 61))
    dr.ellipse((55, 55, 185, 185), fill=(32, 34, 40))
    return im


def compute_streaks(weeks: list[dict[str, Any]]) -> dict[str, Any]:
    days = [d for w in weeks for d in w.get("contributionDays", [])]
    days.sort(key=lambda x: x["date"])
    if not days:
        return {
            "total": 0, "start": "", "end": "",
            "current": 0, "cur_start": "", "cur_end": "",
            "longest": 0, "long_start": "", "long_end": "",
        }
    total = sum(d["contributionCount"] for d in days)
    longest = 0
    long_start = long_end = days[0]["date"]
    run = 0
    run_start = days[0]["date"]
    for d in days:
        if d["contributionCount"] > 0:
            if run == 0:
                run_start = d["date"]
            run += 1
            if run >= longest:
                longest = run
                long_start = run_start
                long_end = d["date"]
        else:
            run = 0

    # Current streak: allow today (last day) to be 0 if yesterday > 0
    current = 0
    cur_start = cur_end = days[-1]["date"]
    idx = len(days) - 1
    if idx >= 0 and days[idx]["contributionCount"] == 0:
        idx -= 1
    if idx >= 0 and days[idx]["contributionCount"] > 0:
        cur_end = days[idx]["date"]
        while idx >= 0 and days[idx]["contributionCount"] > 0:
            cur_start = days[idx]["date"]
            current += 1
            idx -= 1

    def fmt(iso: str) -> str:
        try:
            return dt.date.fromisoformat(iso).strftime("%b %d, %Y")
        except Exception:
            return iso

    return {
        "total": total,
        "start": fmt(days[0]["date"]),
        "end": fmt(days[-1]["date"]),
        "current": current,
        "cur_start": fmt(cur_start) if current else "No active streak",
        "cur_end": fmt(cur_end) if current else "Commit today",
        "longest": longest,
        "long_start": fmt(long_start) if longest else "—",
        "long_end": fmt(long_end) if longest else "—",
    }


# ==============================================================================
# Card 1: Header (1280 x 440)
# ==============================================================================


def render_header(data: dict[str, Any], avatar_im: Image.Image) -> str:
    W, H = 1280, 440
    tr = CardTextTracker()
    cx, cy = 228, 218

    # Embed avatar PNG as circular masked base64
    circ_mask = Image.new("L", (240, 240), 0)
    ImageDraw.Draw(circ_mask).ellipse((0, 0, 239, 239), fill=255)
    rgba = avatar_im.convert("RGBA")
    rgba.putalpha(circ_mask)
    png_buf = io.BytesIO()
    rgba.save(png_buf, format="PNG", optimize=True)
    avatar_b64 = base64.b64encode(png_buf.getvalue()).decode("ascii")

    # ~450 colour tiles sampled from the photo inside r=92 circle
    grid_n = 24
    cell = 7.6
    sampled = avatar_im.resize((grid_n, grid_n), Image.Resampling.BILINEAR)
    tiles_svg: list[str] = []
    half = (grid_n - 1) / 2.0
    tile_idx = 0
    for gy in range(grid_n):
        for gx in range(grid_n):
            nx = (gx - half) / half
            ny = (gy - half) / half
            if nx * nx + ny * ny > 0.96:
                continue
            r, g, b = sampled.getpixel((gx, gy))
            col = rgb_to_hex(r, g, b)
            tx = cx - 92 + gx * cell
            ty = cy - 92 + gy * cell
            angle = math.atan2(ny, nx) + (tile_idx % 7) * 0.14
            dist = 95 + ((tile_idx * 37) % 130)
            dx = math.cos(angle) * dist
            dy = math.sin(angle) * dist
            rot = ((tile_idx * 53) % 240) - 120
            delay = (tile_idx % 24) * 0.055
            tiles_svg.append(
                f'<rect class="av-tile" x="{tx:.1f}" y="{ty:.1f}" width="{cell - 0.6:.1f}" '
                f'height="{cell - 0.6:.1f}" rx="1.6" fill="{col}" '
                f'style="--dx:{dx:.1f}px;--dy:{dy:.1f}px;--r:{rot}deg;--d:{delay:.2f}s"/>'
            )
            tile_idx += 1

    # 52 weekly radial contribution halo bars
    weeks = data["weeks"][-52:]
    week_sums = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    max_w = max(week_sums) if week_sums else 1
    halo_bars: list[str] = []
    for i, w_cnt in enumerate(week_sums):
        ang_deg = (i / 52.0) * 360.0 - 90.0
        ang = math.radians(ang_deg)
        bar_len = 8 + (w_cnt / max(max_w, 1)) * 26
        r1 = 152
        r2 = r1 + bar_len
        x1 = cx + math.cos(ang) * r1
        y1 = cy + math.sin(ang) * r1
        x2 = cx + math.cos(ang) * r2
        y2 = cy + math.sin(ang) * r2
        hcol = heat_color(w_cnt, max_w)
        halo_bars.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{hcol}" stroke-width="3.2" stroke-linecap="round"/>'
        )

    # 8 orbiting tech logos on dashed circle r=132
    orbit_slugs = ["python", "typescript", "react", "nextdotjs", "linux", "git", "docker", "arduino"]
    orbit_items: list[str] = []
    for idx, slug in enumerate(orbit_slugs):
        ang = math.radians((idx / len(orbit_slugs)) * 360.0)
        ox = cx + math.cos(ang) * 132
        oy = cy + math.sin(ang) * 132
        ic = ICONS.get(slug, ICONS["github"])
        col = safe_brand_color_on_cream(neutralize_neon(ic["hex"], idx))
        counter_spin = "" if STATIC else (
            f'<animateTransform attributeName="transform" type="rotate" '
            f'from="0" to="-360" dur="28s" repeatCount="indefinite"/>'
        )
        orbit_items.append(
            f'<g transform="translate({ox:.1f},{oy:.1f})"><g>{counter_spin}'
            f'<circle r="15" fill="#F3EEE6" stroke="{C_BORDER}" stroke-width="1.5"/>'
            f'{icon_path_el(slug, -9, -9, 18, col)}'
            f"</g></g>"
        )

    orbit_spin = "" if STATIC else (
        f'<animateTransform attributeName="transform" type="rotate" '
        f'from="0 {cx} {cy}" to="360 {cx} {cy}" dur="28s" repeatCount="indefinite"/>'
    )
    ring_spin = "" if STATIC else (
        f'<animateTransform attributeName="transform" type="rotate" '
        f'from="0 {cx} {cy}" to="360 {cx} {cy}" dur="8s" repeatCount="indefinite"/>'
    )

    # Right column: whoami, name 70px, typewriter 4 roles, info rows, 4 stats
    rx = 466
    whoami_t = tr.track("~/github $ whoami", "mono-400")
    name_t = tr.track(PROFILE_CONFIG["name"], "bricolage-800")

    # Typewriter roles (cycle on 16s loop)
    roles = PROFILE_CONFIG["roles"]
    role_svg: list[str] = []
    if STATIC:
        rt = tr.track(roles[0], "mono-400")
        rw = FM.measure(roles[0], "mono-400", 20)
        role_svg.append(
            f'<text x="{rx}" y="176" class="f-mono" font-size="20" fill="{C_TANGERINE}">{rt}</text>'
            f'<rect x="{rx + rw + 6:.1f}" y="159" width="11" height="21" rx="2" fill="{C_TANGERINE}"/>'
        )
    else:
        for i, role in enumerate(roles):
            rt = tr.track(role, "mono-400")
            rw = FM.measure(role, "mono-400", 20)
            clip_id = f"rc{i}"
            role_svg.append(
                f'<g class="role-slot role-slot-{i}">'
                f'<text x="{rx}" y="176" class="f-mono" font-size="20" fill="{C_TANGERINE}" '
                f'clip-path="url(#{clip_id})">{rt}</text>'
                f'<rect class="tw-cursor" x="{rx}" y="159" width="11" height="21" rx="2" fill="{C_TANGERINE}">'
                f'<animate attributeName="x" values="{rx};{rx + rw + 6:.1f};{rx + rw + 6:.1f};{rx}" '
                f'keyTimes="0;0.35;0.85;1" dur="4s" begin="{i * 4}s; ra{i}.end + 12s"/>'
                f"</rect></g>"
            )

    # Info lines with drawn icons
    info_lines = [
        ("pin", PROFILE_CONFIG["location"], C_BUTTER),
        ("cap", PROFILE_CONFIG["college"], C_SAGE),
        ("spark", f"Learning: {PROFILE_CONFIG['learning']}", C_BLUSH),
    ]
    info_svg: list[str] = []
    iy = 224
    for kind, label, col in info_lines:
        lt = tr.track(label, "bricolage-500")
        if kind == "pin":
            ico = (
                f'<path d="M{rx + 9},{iy - 14} a6,6 0 1,1 0.1,0 Z" fill="none" stroke="{col}" stroke-width="1.8"/>'
                f'<path d="M{rx + 9},{iy - 14} C{rx + 14},{iy - 14} {rx + 15},{iy - 6} {rx + 9},{iy} '
                f'C{rx + 3},{iy - 6} {rx + 4},{iy - 14} {rx + 9},{iy - 14} Z" fill="none" stroke="{col}" stroke-width="1.8"/>'
                f'<circle cx="{rx + 9}" cy="{iy - 9}" r="2.2" fill="{col}"/>'
            )
        elif kind == "cap":
            ico = (
                f'<polygon points="{rx + 9},{iy - 15} {rx + 18},{iy - 10} {rx + 9},{iy - 5} {rx},{iy - 10}" '
                f'fill="none" stroke="{col}" stroke-width="1.7" stroke-linejoin="round"/>'
                f'<path d="M{rx + 4},{iy - 7} v4 c0,2 10,2 10,0 v-4" fill="none" stroke="{col}" stroke-width="1.6"/>'
            )
        else:
            ico = (
                f'<path d="M{rx + 9},{iy - 16} L{rx + 11.5},{iy - 10.5} L{rx + 17},{iy - 8} '
                f'L{rx + 11.5},{iy - 5.5} L{rx + 9},{iy} L{rx + 6.5},{iy - 5.5} L{rx + 1},{iy - 8} '
                f'L{rx + 6.5},{iy - 10.5} Z" fill="{col}"/>'
            )
        info_svg.append(
            f'{ico}<text x="{rx + 28}" y="{iy - 3}" class="f-med" font-size="16" fill="{C_TEXT}">{lt}</text>'
        )
        iy += 31

    # 4 KPI pills (followers, stars, repos, yearly contributions)
    kpis = [
        ("FOLLOWERS", str(data["followers"]), C_TANGERINE),
        ("STARS", str(data["stars"]), C_BUTTER),
        ("REPOS", str(data["repos"]), C_SAGE),
        ("YEARLY", str(data["total_contributions"]), C_BLUSH),
    ]
    kpi_svg: list[str] = []
    kx = rx
    for klabel, kval, kcol in kpis:
        kt = tr.track(klabel, "mono-400")
        vt = tr.track(kval, "bricolage-700")
        kw = max(142.0, FM.measure(klabel, "mono-400", 11) + 48)
        kpi_svg.append(
            f'<rect x="{kx:.1f}" y="330" width="{kw:.1f}" height="68" rx="14" fill="#16181C" stroke="{C_BORDER}"/>'
            f'<circle cx="{kx + 18:.1f}" cy="350" r="4" fill="{kcol}"/>'
            f'<text x="{kx + 28:.1f}" y="354" class="f-mono" font-size="11" fill="{C_MUTED}">{kt}</text>'
            f'<text x="{kx + 18:.1f}" y="384" class="f-bold" font-size="24" fill="{C_TEXT}">{vt}</text>'
        )
        kx += kw + 16

    # Status bubble on avatar
    st_text = tr.track(PROFILE_CONFIG["status"], "mono-400")
    st_w = FM.measure(PROFILE_CONFIG["status"], "mono-400", 11.5) + 34

    defs = f"""
      <clipPath id="avClip"><circle cx="{cx}" cy="{cy}" r="90"/></clipPath>
      <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="{C_TANGERINE}"/>
        <stop offset="50%" stop-color="{C_BUTTER}"/>
        <stop offset="100%" stop-color="{C_SAGE}"/>
      </linearGradient>
      <linearGradient id="scanGrad" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
        <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.48"/>
        <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
      </linearGradient>
    """
    if not STATIC:
        for i, role in enumerate(roles):
            rw = FM.measure(role, "mono-400", 20)
            defs += (
                f'<clipPath id="rc{i}"><rect x="{rx}" y="152" width="{rw + 4:.1f}" height="32">'
                f'<animate id="ra{i}" attributeName="width" values="0;{rw + 4:.1f};{rw + 4:.1f};0" '
                f'keyTimes="0;0.35;0.85;1" dur="4s" begin="{i * 4}s; ra{i}.end + 12s"/>'
                f"</rect></clipPath>\n"
            )

    extra_css = """
      .av-tile{animation:tileFly 14s cubic-bezier(.22,.85,.36,1) infinite;animation-delay:var(--d);transform-box:fill-box;transform-origin:center;}
      .av-photo{animation:photoFade 14s ease-in-out infinite;}
      .av-scan{animation:scanSweep 14s ease-in-out infinite;}
      .role-slot{opacity:0;}
      .role-slot-0{animation:roleShow 16s steps(1,end) 0s infinite;}
      .role-slot-1{animation:roleShow 16s steps(1,end) 4s infinite;}
      .role-slot-2{animation:roleShow 16s steps(1,end) 8s infinite;}
      .role-slot-3{animation:roleShow 16s steps(1,end) 12s infinite;}
      .tw-cursor{animation:blinkCur .75s steps(1,end) infinite;}
      @keyframes tileFly{
        0%{transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(0.3);opacity:0;}
        14%{transform:translate(0,0) rotate(0deg) scale(1);opacity:1;}
        36%{transform:translate(0,0) rotate(0deg) scale(1);opacity:0;}
        76%{transform:translate(0,0) rotate(0deg) scale(1);opacity:0;}
        88%{transform:translate(0,0) rotate(0deg) scale(1);opacity:1;}
        100%{transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(0.3);opacity:0;}
      }
      @keyframes photoFade{0%,20%{opacity:0;}32%,78%{opacity:1;}88%,100%{opacity:0;}}
      @keyframes scanSweep{0%,34%{transform:translateX(-220px);opacity:0;}42%{opacity:0.9;}54%{transform:translateX(220px);opacity:0;}100%{opacity:0;}}
      @keyframes roleShow{0%{opacity:1;}25%,100%{opacity:0;}}
      @keyframes blinkCur{0%,49%{opacity:1;}50%,100%{opacity:0;}}
    """

    tiles_layer = "" if STATIC else f'<g clip-path="url(#avClip)">{"".join(tiles_svg)}</g>'
    scan_layer = (
        ""
        if STATIC
        else f'<g clip-path="url(#avClip)"><rect class="av-scan" x="{cx - 30}" y="{cy - 100}" width="60" height="200" fill="url(#scanGrad)" transform="rotate(18 {cx} {cy})"/></g>'
    )

    body = f"""
      <g>{"".join(halo_bars)}</g>
      <circle cx="{cx}" cy="{cy}" r="132" fill="none" stroke="{C_BORDER}" stroke-width="1.5" stroke-dasharray="5 6"/>
      <g>{orbit_spin}{"".join(orbit_items)}</g>
      <g>{ring_spin}<circle cx="{cx}" cy="{cy}" r="96" fill="none" stroke="url(#ringGrad)" stroke-width="4" stroke-dasharray="140 24 80 24"/></g>
      <circle cx="{cx}" cy="{cy}" r="90" fill="#16181C"/>
      <image class="av-photo" href="data:image/png;base64,{avatar_b64}" x="{cx - 90}" y="{cy - 90}" width="180" height="180" clip-path="url(#avClip)"/>
      {tiles_layer}
      {scan_layer}
      <rect x="{cx - st_w / 2:.1f}" y="388" width="{st_w:.1f}" height="28" rx="14" fill="#16181C" stroke="{C_BORDER}"/>
      <circle cx="{cx - st_w / 2 + 15:.1f}" cy="402" r="4.5" fill="{C_SAGE}"/>
      <text x="{cx - st_w / 2 + 26:.1f}" y="406" class="f-mono" font-size="11.5" fill="{C_TEXT}">{st_text}</text>

      <text x="{rx}" y="58" class="f-mono" font-size="15" fill="{C_MUTED}">{whoami_t}</text>
      <text x="{rx}" y="132" class="f-xbold" font-size="70" letter-spacing="-1.5" fill="{C_TEXT}">{name_t}</text>
      {"".join(role_svg)}
      {"".join(info_svg)}
      {"".join(kpi_svg)}
    """
    return svg_shell(W, H, tr, extra_css, defs, body, f"{PROFILE_CONFIG['name']} GitHub Header")


# ==============================================================================
# Card 2: About Chat App (1280 x 620)
# ==============================================================================


def render_about_chat(avatar_im: Image.Image) -> str:
    W, H = 1280, 620
    tr = CardTextTracker()

    mini = avatar_im.resize((44, 44), Image.Resampling.LANCZOS).convert("RGBA")
    mask = Image.new("L", (44, 44), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 43, 43), fill=255)
    mini.putalpha(mask)
    buf = io.BytesIO()
    mini.save(buf, format="PNG")
    mini_b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    h_name = tr.track(PROFILE_CONFIG["name"], "bricolage-700")
    h_status = tr.track("online · usually replies in a commit", "mono-400")
    h_badge = tr.track("CHAT · ABOUT ME", "mono-400")

    bubbles_svg: list[str] = []
    css_slots: list[str] = []
    y = 92
    for idx, (side, msg) in enumerate(PROFILE_CONFIG["chat"]):
        lines = FM.wrap_text(msg, "bricolage-500", 16, 620)
        max_lw = max(FM.measure(ln, "bricolage-500", 16) for ln in lines)
        bw = max_lw + 36
        bh = 22 + len(lines) * 21
        bx = 44 if side == "q" else W - 44 - bw
        fill = "#1C1E22" if side == "q" else C_TANGERINE
        tfill = C_TEXT if side == "q" else C_BG
        stroke = C_BORDER if side == "q" else C_TANGERINE

        text_els = "".join(
            f'<text x="{bx + 18:.1f}" y="{y + 26 + li * 21:.1f}" class="f-med" font-size="16" fill="{tfill}">'
            f'{tr.track(ln, "bricolage-500")}</text>'
            for li, ln in enumerate(lines)
        )

        tx = bx + 12
        typing_dots = ""
        if not STATIC:
            typing_dots = (
                f'<g class="typing typing-{idx}">'
                f'<rect x="{bx:.1f}" y="{y + 6:.1f}" width="64" height="32" rx="16" fill="#1C1E22" stroke="{C_BORDER}"/>'
                f'<circle class="td td1" cx="{tx + 12:.1f}" cy="{y + 22:.1f}" r="3.5" fill="{C_MUTED}"/>'
                f'<circle class="td td2" cx="{tx + 24:.1f}" cy="{y + 22:.1f}" r="3.5" fill="{C_MUTED}"/>'
                f'<circle class="td td3" cx="{tx + 36:.1f}" cy="{y + 22:.1f}" r="3.5" fill="{C_MUTED}"/>'
                f"</g>"
            )

        bubbles_svg.append(
            f"{typing_dots}"
            f'<g class="bubble bubble-{idx}">'
            f'<rect x="{bx:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="16" fill="{fill}" stroke="{stroke}"/>'
            f"{text_els}</g>"
        )

        # 22s loop: each item takes ~2.2s (0.8s typing -> bubble stays until 92%)
        t_start = idx * 10
        t_pop = t_start + 4
        css_slots.append(
            f".typing-{idx}{{animation:ty{idx} 22s linear infinite;}}"
            f"@keyframes ty{idx}{{0%,{t_start}%{{opacity:0;}}{t_start + 0.5}%,{t_pop - 0.5}%{{opacity:1;}}{t_pop}%,100%{{opacity:0;}}}}"
            f".bubble-{idx}{{animation:bb{idx} 22s ease-out infinite;}}"
            f"@keyframes bb{idx}{{0%,{t_pop - 0.5}%{{opacity:0;transform:translateY(6px);}}{t_pop + 1.5}%,90%{{opacity:1;transform:translateY(0);}}96%,100%{{opacity:0;}}}}"
        )
        y += bh + 16

    extra_css = (
        "\n".join(css_slots)
        + "\n.td{animation:dotBounce .9s ease-in-out infinite;}"
        + ".td2{animation-delay:.15s;}.td3{animation-delay:.3s;}"
        + "@keyframes dotBounce{0%,80%,100%{transform:translateY(0);}40%{transform:translateY(-4px);}}"
    )
    body = f"""
      <rect x="1" y="1" width="{W - 2}" height="74" rx="18" fill="#14161A"/>
      <rect x="1" y="56" width="{W - 2}" height="20" fill="#14161A"/>
      <line x1="0" y1="76" x2="{W}" y2="76" stroke="{C_BORDER}"/>
      <image href="data:image/png;base64,{mini_b64}" x="36" y="16" width="44" height="44"/>
      <circle cx="72" cy="52" r="6" fill="{C_SAGE}" stroke="#14161A" stroke-width="2"/>
      <text x="96" y="36" class="f-bold" font-size="18" fill="{C_TEXT}">{h_name}</text>
      <text x="96" y="57" class="f-mono" font-size="12.5" fill="{C_SAGE}">{h_status}</text>
      <text x="{W - 44}" y="44" text-anchor="end" class="f-mono" font-size="12" fill="{C_MUTED}">{h_badge}</text>
      {"".join(bubbles_svg)}
    """
    return svg_shell(W, H, tr, extra_css, "", body, "About Arjun Satheesh Chat")


# ==============================================================================
# Card 3: Tech Stack 3D Orbiting Balls (1280 x 540)
# ==============================================================================


def render_tech_stack() -> str:
    W, H = 1280, 540
    tr = CardTextTracker()

    title_t = tr.track("Tech Stack · 36 Tools on 3D Orbit Rings", "bricolage-700")
    sub_t = tr.track("36 GLOSSY 3D SPHERES · ALTERNATING SMIL DEPTH ORBITS", "mono-400")

    defs = f"""
      <radialGradient id="creamBall" cx="35%" cy="30%" r="70%">
        <stop offset="0%" stop-color="#FFFFFF"/>
        <stop offset="52%" stop-color="#ECE4D8"/>
        <stop offset="86%" stop-color="#C8BEB0"/>
        <stop offset="100%" stop-color="#B7AD9E"/>
      </radialGradient>
      <filter id="ballShadow" x="-30%" y="-30%" width="160%" height="160%">
        <feDropShadow dx="0" dy="5" stdDeviation="4" flood-color="#000000" flood-opacity="0.55"/>
      </filter>
    """

    ring_centers = [(236, 300), (640, 300), (1044, 300)]
    rx, ry = 166, 84
    tilt_deg = -14

    rings_svg: list[str] = []
    for r_idx, ring in enumerate(TECH_RINGS):
        cx, cy = ring_centers[r_idx]
        rtitle = tr.track(ring["title"], "mono-400")
        rcol = ring["color"]
        dur = ring["dur"]
        direction = ring["dir"]
        tools = ring["tools"]
        n_tools = len(tools)

        # Sample 24 keyframes around the tilted ellipse for smooth SMIL path & depth sorting
        steps = 24
        back_nodes: list[str] = []
        front_nodes: list[str] = []

        for t_idx, slug in enumerate(tools):
            ic = ICONS.get(slug, ICONS["github"])
            logo_col = safe_brand_color_on_cream(neutralize_neon(ic["hex"], t_idx))
            phase0 = (t_idx / n_tools) * 2 * math.pi

            trans_vals: list[str] = []
            scale_vals: list[str] = []
            back_op_vals: list[str] = []
            front_op_vals: list[str] = []
            kts: list[str] = []

            for s in range(steps + 1):
                frac = s / steps
                ang = phase0 + direction * frac * 2 * math.pi
                lx = math.cos(ang) * rx
                ly = math.sin(ang) * ry
                depth = math.sin(ang)  # -1 = far back, +1 = closest front
                sc = 0.64 + ((depth + 1) / 2.0) * 0.44
                trans_vals.append(f"{lx:.1f},{ly:.1f}")
                scale_vals.append(f"{sc:.3f}")
                if depth < 0:
                    back_op_vals.append(f"{0.42 + ((depth + 1) * 0.35):.2f}")
                    front_op_vals.append("0")
                else:
                    back_op_vals.append("0")
                    front_op_vals.append("1")
                kts.append(f"{frac:.3f}")

            kt_str = ";".join(kts)
            tv_str = ";".join(trans_vals)
            sv_str = ";".join(scale_vals)

            ball_inner = (
                f'<circle r="24" fill="url(#creamBall)" stroke="rgba(255,255,255,0.45)" stroke-width="1" filter="url(#ballShadow)"/>'
                f'<ellipse cx="-7" cy="-9" rx="8" ry="4.5" fill="#FFFFFF" opacity="0.72" transform="rotate(-28 -7 -9)"/>'
                f'{icon_path_el(slug, -12, -12, 24, logo_col)}'
            )

            if STATIC:
                x0, y0 = trans_vals[0].split(",")
                s0 = scale_vals[0]
                target = back_nodes if float(back_op_vals[0]) > 0 else front_nodes
                op0 = back_op_vals[0] if float(back_op_vals[0]) > 0 else "1"
                target.append(
                    f'<g transform="translate({x0},{y0}) scale({s0})" opacity="{op0}">{ball_inner}</g>'
                )
            else:
                back_nodes.append(
                    f'<g opacity="{back_op_vals[0]}">'
                    f'<animate attributeName="opacity" values="{";".join(back_op_vals)}" keyTimes="{kt_str}" dur="{dur}s" repeatCount="indefinite" calcMode="discrete"/>'
                    f'<animateTransform attributeName="transform" type="translate" values="{tv_str}" keyTimes="{kt_str}" dur="{dur}s" repeatCount="indefinite"/>'
                    f'<g><animateTransform attributeName="transform" type="scale" values="{sv_str}" keyTimes="{kt_str}" dur="{dur}s" repeatCount="indefinite"/>'
                    f"{ball_inner}</g></g>"
                )
                front_nodes.append(
                    f'<g opacity="{front_op_vals[0]}">'
                    f'<animate attributeName="opacity" values="{";".join(front_op_vals)}" keyTimes="{kt_str}" dur="{dur}s" repeatCount="indefinite" calcMode="discrete"/>'
                    f'<animateTransform attributeName="transform" type="translate" values="{tv_str}" keyTimes="{kt_str}" dur="{dur}s" repeatCount="indefinite"/>'
                    f'<g><animateTransform attributeName="transform" type="scale" values="{sv_str}" keyTimes="{kt_str}" dur="{dur}s" repeatCount="indefinite"/>'
                    f"{ball_inner}</g></g>"
                )

        # Back arc + front arc of dashed ellipse
        back_arc = f'<path d="M {-rx},0 A {rx},{ry} 0 0,1 {rx},0" fill="none" stroke="{rcol}" stroke-opacity="0.32" stroke-width="1.5" stroke-dasharray="4 5"/>'
        front_arc = f'<path d="M {rx},0 A {rx},{ry} 0 0,1 {-rx},0" fill="none" stroke="{rcol}" stroke-opacity="0.72" stroke-width="1.8" stroke-dasharray="4 5"/>'

        rings_svg.append(
            f'<text x="{cx}" y="128" text-anchor="middle" class="f-mono" font-size="13" fill="{rcol}">{rtitle}</text>'
            f'<g transform="translate({cx},{cy}) rotate({tilt_deg})">'
            f"{back_arc}{''.join(back_nodes)}"
            f'<circle r="14" fill="#16181C" stroke="{rcol}" stroke-width="2"/>'
            f'<circle r="5" fill="{rcol}"/>'
            f"{front_arc}{''.join(front_nodes)}"
            f"</g>"
        )

    body = f"""
      <text x="38" y="52" class="f-bold" font-size="26" fill="{C_TEXT}">{title_t}</text>
      <text x="{W - 38}" y="50" text-anchor="end" class="f-mono" font-size="12" fill="{C_MUTED}">{sub_t}</text>
      <line x1="38" y1="74" x2="{W - 38}" y2="74" stroke="{C_BORDER}"/>
      {"".join(rings_svg)}
    """
    return svg_shell(W, H, tr, "", defs, body, "3D Orbiting Tech Stack")


# ==============================================================================
# Card 4a: GitHub Stats Isometric 3D Bars + Gold Rank Coin (630 x 380)
# ==============================================================================


def compute_rank(data: dict[str, Any]) -> str:
    score = (
        data["commits"] * 1.2
        + data["prs"] * 5
        + data["stars"] * 6
        + data["followers"] * 4
        + data["repos"] * 8
    )
    if score >= 900:
        return "S"
    if score >= 500:
        return "A+"
    if score >= 260:
        return "A"
    if score >= 140:
        return "A-"
    if score >= 60:
        return "B+"
    return "B"


def render_stats_half(data: dict[str, Any]) -> str:
    W, H = 630, 380
    tr = CardTextTracker()

    title_t = tr.track("GitHub Stats", "bricolage-700")
    sub_t = tr.track("LOG-SCALED 3D BARS", "mono-400")

    metrics = [
        ("Commits", data["commits"], C_TANGERINE),
        ("PRs", data["prs"], C_BUTTER),
        ("Issues", data["issues"], C_SAGE),
        ("Stars", data["stars"], C_BLUSH),
        ("Repos", data["repos"], C_TANGERINE),
        ("Contrib", data["contributed_to"], C_SAGE),
    ]
    max_log = max(math.log10(v + 1) for _, v, _ in metrics) or 1.0

    bars_svg: list[str] = []
    floor_y = 300
    dx, dy = 14, -8  # isometric depth vector
    bar_w = 34
    start_x = 46

    for idx, (lbl, val, col) in enumerate(metrics):
        bx = start_x + idx * 62
        bh = 22 + (math.log10(val + 1) / max_log) * 165
        top_y = floor_y - bh
        col_dark = adjust_luminance(col, 0.72)
        col_light = adjust_luminance(col, 1.08)

        lt = tr.track(lbl, "mono-400")
        vt = tr.track(str(val), "bricolage-700")

        delay = f"{idx * 0.14:.2f}s"
        if STATIC:
            grow_front = ""
            grow_top = ""
            grow_side = ""
        else:
            grow_front = f'<animate attributeName="height" values="0;{bh:.1f}" dur="1s" begin="{delay}" fill="freeze"/><animate attributeName="y" values="{floor_y};{top_y:.1f}" dur="1s" begin="{delay}" fill="freeze"/>'
            grow_side = f'<animate attributeName="points" values="{bx + bar_w},{floor_y} {bx + bar_w + dx},{floor_y + dy} {bx + bar_w + dx},{floor_y + dy} {bx + bar_w},{floor_y};{bx + bar_w},{top_y:.1f} {bx + bar_w + dx},{top_y + dy:.1f} {bx + bar_w + dx},{floor_y + dy} {bx + bar_w},{floor_y}" dur="1s" begin="{delay}" fill="freeze"/>'
            grow_top = f'<animate attributeName="points" values="{bx},{floor_y} {bx + dx},{floor_y + dy} {bx + bar_w + dx},{floor_y + dy} {bx + bar_w},{floor_y};{bx},{top_y:.1f} {bx + dx},{top_y + dy:.1f} {bx + bar_w + dx},{top_y + dy:.1f} {bx + bar_w},{top_y:.1f}" dur="1s" begin="{delay}" fill="freeze"/>'

        val_el = (
            f'<text x="{bx + bar_w / 2 + 5:.1f}" y="{top_y + dy - 8:.1f}" text-anchor="middle" '
            f'class="f-bold" font-size="14" fill="{C_TEXT}">{vt}'
            + ("" if STATIC else f'<animate attributeName="opacity" values="0;1" dur="0.4s" begin="{0.85 + idx * 0.14:.2f}s" fill="freeze"/>')
            + "</text>"
        )

        bars_svg.append(
            f'<rect x="{bx}" y="{top_y if STATIC else floor_y:.1f}" width="{bar_w}" height="{bh if STATIC else 0:.1f}" fill="{col}">{grow_front}</rect>'
            f'<polygon points="{bx + bar_w},{top_y:.1f} {bx + bar_w + dx},{top_y + dy:.1f} {bx + bar_w + dx},{floor_y + dy} {bx + bar_w},{floor_y}" fill="{col_dark}">{grow_side}</polygon>'
            f'<polygon points="{bx},{top_y:.1f} {bx + dx},{top_y + dy:.1f} {bx + bar_w + dx},{top_y + dy:.1f} {bx + bar_w},{top_y:.1f}" fill="{col_light}">{grow_top}</polygon>'
            f"{val_el}"
            f'<text x="{bx + bar_w / 2:.1f}" y="{floor_y + 24}" text-anchor="middle" class="f-mono" font-size="11" fill="{C_MUTED}">{lt}</text>'
        )

    # Gold 3D rank coin on right (cx=518, cy=206)
    rank = compute_rank(data)
    rank_t = tr.track(rank, "bricolage-800")
    rank_lbl = tr.track("RANK", "mono-400")
    coin_cx, coin_cy = 518, 206

    defs = f"""
      <linearGradient id="goldCoin" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="#FFF2B2"/>
        <stop offset="45%" stop-color="{C_BUTTER}"/>
        <stop offset="100%" stop-color="#C98A1A"/>
      </linearGradient>
    """
    extra_css = (
        ""
        if STATIC
        else f".coin-spin{{transform-origin:{coin_cx}px {coin_cy}px;animation:coinFlip 6s ease-in-out infinite;}}"
        f"@keyframes coinFlip{{0%,72%{{transform:scaleX(1);}}85%{{transform:scaleX(0.08);}}98%,100%{{transform:scaleX(1);}}}}"
    )

    body = f"""
      <text x="30" y="46" class="f-bold" font-size="22" fill="{C_TEXT}">{title_t}</text>
      <text x="{W - 30}" y="44" text-anchor="end" class="f-mono" font-size="11" fill="{C_MUTED}">{sub_t}</text>
      <line x1="30" y1="64" x2="{W - 30}" y2="64" stroke="{C_BORDER}"/>
      <line x1="36" y1="{floor_y}" x2="416" y2="{floor_y}" stroke="{C_BORDER}" stroke-width="1.5"/>
      {"".join(bars_svg)}
      <g class="coin-spin">
        <circle cx="{coin_cx + 6}" cy="{coin_cy + 4}" r="60" fill="#8A5C0C"/>
        <circle cx="{coin_cx}" cy="{coin_cy}" r="60" fill="url(#goldCoin)" stroke="#FFF6D1" stroke-width="2.5"/>
        <circle cx="{coin_cx}" cy="{coin_cy}" r="49" fill="none" stroke="#9C6A10" stroke-width="1.5" stroke-dasharray="4 3"/>
        <text x="{coin_cx}" y="{coin_cy + 15}" text-anchor="middle" class="f-xbold" font-size="44" fill="{C_BG}">{rank_t}</text>
      </g>
      <text x="{coin_cx}" y="{coin_cy + 88}" text-anchor="middle" class="f-mono" font-size="12" fill="{C_BUTTER}">{rank_lbl}</text>
    """
    return svg_shell(W, H, tr, extra_css, defs, body, "GitHub Stats")


# ==============================================================================
# Card 4b: Most Used Languages 3D Extruded Donut (630 x 380)
# ==============================================================================


def render_languages_half(data: dict[str, Any]) -> str:
    W, H = 630, 380
    tr = CardTextTracker()

    title_t = tr.track("Most Used Languages", "bricolage-700")
    sub_t = tr.track("BY CODE BYTES", "mono-400")

    langs = data["languages"]
    total_b = sum(l["bytes"] for l in langs) or 1
    cx, cy = 195, 206
    rx, ry = 120, 68
    irx, iry = 62, 34
    depth_h = 22

    # Build 3D extruded donut slices
    start_ang = -math.pi * 0.25
    walls_svg: list[str] = []
    tops_svg: list[str] = []
    legend_svg: list[str] = []

    for idx, lang in enumerate(langs):
        frac = lang["bytes"] / total_b
        sweep = frac * 2 * math.pi
        end_ang = start_ang + sweep
        col = lang["color"]
        col_dark = adjust_luminance(col, 0.65)
        large = 1 if sweep > math.pi else 0

        x1o, y1o = cx + math.cos(start_ang) * rx, cy + math.sin(start_ang) * ry
        x2o, y2o = cx + math.cos(end_ang) * rx, cy + math.sin(end_ang) * ry
        x1i, y1i = cx + math.cos(start_ang) * irx, cy + math.sin(start_ang) * iry
        x2i, y2i = cx + math.cos(end_ang) * irx, cy + math.sin(end_ang) * iry

        top_path = (
            f"M {x1o:.1f},{y1o:.1f} A {rx},{ry} 0 {large},1 {x2o:.1f},{y2o:.1f} "
            f"L {x2i:.1f},{y2i:.1f} A {irx},{iry} 0 {large},0 {x1i:.1f},{y1i:.1f} Z"
        )
        # Extruded outer wall (drawn for slices that pass through front half sin>0)
        wall_path = (
            f"M {x1o:.1f},{y1o:.1f} A {rx},{ry} 0 {large},1 {x2o:.1f},{y2o:.1f} "
            f"L {x2o:.1f},{y2o + depth_h:.1f} A {rx},{ry} 0 {large},0 {x1o:.1f},{y1o + depth_h:.1f} Z"
        )

        cls = "top-slice" if idx == 0 else f"slice slice-{idx}"
        walls_svg.append(f'<g class="{cls}"><path d="{wall_path}" fill="{col_dark}"/></g>')
        tops_svg.append(f'<g class="{cls}"><path d="{top_path}" fill="{col}" stroke="{C_BG}" stroke-width="1.2"/></g>')

        # Legend row
        ly = 132 + idx * 44
        pct_str = f"{frac * 100:.1f}%"
        nt = tr.track(lang["name"], "bricolage-500")
        pt = tr.track(pct_str, "mono-400")
        legend_svg.append(
            f'<rect x="372" y="{ly - 13}" width="12" height="12" rx="3" fill="{col}"/>'
            f'<text x="394" y="{ly - 2}" class="f-med" font-size="16" fill="{C_TEXT}">{nt}</text>'
            f'<text x="{W - 36}" y="{ly - 2}" text-anchor="end" class="f-mono" font-size="14" fill="{C_MUTED}">{pt}</text>'
            f'<rect x="394" y="{ly + 8}" width="200" height="4" rx="2" fill="#1C1E22"/>'
            f'<rect x="394" y="{ly + 8}" width="{200 * frac:.1f}" height="4" rx="2" fill="{col}"/>'
        )
        start_ang = end_ang

    extra_css = (
        ""
        if STATIC
        else """
        .top-slice{animation:liftTop 5s ease-in-out infinite;}
        .slice-1{animation:dropIn .7s ease-out .1s both;}
        .slice-2{animation:dropIn .7s ease-out .22s both;}
        .slice-3{animation:dropIn .7s ease-out .34s both;}
        .slice-4{animation:dropIn .7s ease-out .46s both;}
        @keyframes liftTop{0%,100%{transform:translateY(0);}45%,65%{transform:translateY(-12px);}}
        @keyframes dropIn{from{opacity:0;transform:translateY(-16px);}to{opacity:1;transform:translateY(0);}}
        """
    )

    body = f"""
      <text x="30" y="46" class="f-bold" font-size="22" fill="{C_TEXT}">{title_t}</text>
      <text x="{W - 30}" y="44" text-anchor="end" class="f-mono" font-size="11" fill="{C_MUTED}">{sub_t}</text>
      <line x1="30" y1="64" x2="{W - 30}" y2="64" stroke="{C_BORDER}"/>
      {"".join(walls_svg)}
      {"".join(tops_svg)}
      {"".join(legend_svg)}
    """
    return svg_shell(W, H, tr, extra_css, "", body, "Most Used Languages")


# ==============================================================================
# Card 5: Streak Card (1280 x 250)
# ==============================================================================


def render_streak(data: dict[str, Any]) -> str:
    W, H = 1280, 250
    tr = CardTextTracker()
    st = compute_streaks(data["weeks"])

    t_tot_v = tr.track(str(st["total"]), "bricolage-800")
    t_tot_l = tr.track("Total Contributions", "bricolage-500")
    t_tot_r = tr.track(f"{st['start']} – {st['end']}", "mono-400")

    t_cur_v = tr.track(str(st["current"]), "bricolage-800")
    t_cur_l = tr.track("Current Streak", "bricolage-700")
    t_cur_r = tr.track(f"{st['cur_start']} – {st['cur_end']}", "mono-400")

    t_lng_v = tr.track(str(st["longest"]), "bricolage-800")
    t_lng_l = tr.track("Longest Streak", "bricolage-500")
    t_lng_r = tr.track(f"{st['long_start']} – {st['long_end']}", "mono-400")

    # Progress ring around current streak (goal 30 days)
    ring_r = 56
    circ = 2 * math.pi * ring_r
    pct = min(1.0, max(0.08, st["current"] / 30.0))
    dash = circ * pct

    cx = W // 2
    flame_cx, flame_cy = cx, 50
    extra_css = (
        ""
        if STATIC
        else """
        .flame-outer{transform-origin:640px 66px;animation:flameFlicker 1.6s ease-in-out infinite;}
        .flame-inner{transform-origin:640px 66px;animation:flameFlicker 1.2s ease-in-out infinite reverse;}
        @keyframes flameFlicker{0%,100%{transform:scale(1) rotate(-2deg);}50%{transform:scale(1.09,1.14) rotate(2deg);}}
        """
    )
    ring_anim = (
        ""
        if STATIC
        else f'<animate attributeName="stroke-dashoffset" values="{circ:.1f};{circ - dash:.1f}" dur="1.4s" fill="freeze"/>'
    )

    body = f"""
      <line x1="426" y1="36" x2="426" y2="214" stroke="{C_BORDER}"/>
      <line x1="854" y1="36" x2="854" y2="214" stroke="{C_BORDER}"/>

      <text x="213" y="110" text-anchor="middle" class="f-xbold" font-size="52" fill="{C_TEXT}">{t_tot_v}</text>
      <text x="213" y="148" text-anchor="middle" class="f-med" font-size="18" fill="{C_SAGE}">{t_tot_l}</text>
      <text x="213" y="182" text-anchor="middle" class="f-mono" font-size="12" fill="{C_MUTED}">{t_tot_r}</text>

      <circle cx="{cx}" cy="118" r="{ring_r}" fill="none" stroke="#1C1E22" stroke-width="7"/>
      <circle cx="{cx}" cy="118" r="{ring_r}" fill="none" stroke="{C_TANGERINE}" stroke-width="7" stroke-linecap="round"
        stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ - dash if STATIC else circ:.1f}" transform="rotate(-90 {cx} 118)">
        {ring_anim}
      </circle>
      <circle cx="{cx}" cy="52" r="18" fill="{C_BG}"/>
      <path class="flame-outer" d="M{flame_cx},{flame_cy - 18} C{flame_cx + 12},{flame_cy - 4} {flame_cx + 14},{flame_cy + 14} {flame_cx},{flame_cy + 16} C{flame_cx - 14},{flame_cy + 14} {flame_cx - 12},{flame_cy - 4} {flame_cx},{flame_cy - 18} Z" fill="{C_TANGERINE}"/>
      <path class="flame-inner" d="M{flame_cx},{flame_cy - 7} C{flame_cx + 6},{flame_cy + 2} {flame_cx + 7},{flame_cy + 12} {flame_cx},{flame_cy + 13} C{flame_cx - 7},{flame_cy + 12} {flame_cx - 6},{flame_cy + 2} {flame_cx},{flame_cy - 7} Z" fill="{C_BUTTER}"/>
      <text x="{cx}" y="135" text-anchor="middle" class="f-xbold" font-size="44" fill="{C_TANGERINE}">{t_cur_v}</text>
      <text x="{cx}" y="200" text-anchor="middle" class="f-bold" font-size="18" fill="{C_TANGERINE}">{t_cur_l}</text>
      <text x="{cx}" y="224" text-anchor="middle" class="f-mono" font-size="12" fill="{C_MUTED}">{t_cur_r}</text>

      <text x="1067" y="110" text-anchor="middle" class="f-xbold" font-size="52" fill="{C_TEXT}">{t_lng_v}</text>
      <text x="1067" y="148" text-anchor="middle" class="f-med" font-size="18" fill="{C_BUTTER}">{t_lng_l}</text>
      <text x="1067" y="182" text-anchor="middle" class="f-mono" font-size="12" fill="{C_MUTED}">{t_lng_r}</text>
    """
    return svg_shell(W, H, tr, extra_css, "", body, "GitHub Contribution Streaks")


# ==============================================================================
# Card 6: Contribution Tetris (1280 x 340)
# ==============================================================================


def render_tetris(data: dict[str, Any]) -> str:
    W, H = 1280, 340
    tr = CardTextTracker()
    weeks = data["weeks"][-53:]
    all_days = [d for w in weeks for d in w["contributionDays"]]
    max_c = max((d["contributionCount"] for d in all_days), default=1) or 1
    busiest = max(all_days, key=lambda d: d["contributionCount"]) if all_days else {"date": "—", "contributionCount": 0}
    today_date = all_days[-1]["date"] if all_days else ""

    title_t = tr.track("Contribution Tetris", "bricolage-700")
    sub_t = tr.track(f"{data['total_contributions']} CONTRIBUTIONS IN LAST 53 WEEKS", "mono-400")
    less_t = tr.track("Less", "mono-400")
    more_t = tr.track("More", "mono-400")

    gx, gy = 78, 128
    step = 21
    cell = 16.5

    # Weekday labels
    wd_labels = [(1, "Mon"), (3, "Wed"), (5, "Fri")]
    wd_svg = "".join(
        f'<text x="{gx - 12}" y="{gy + r * step + 13}" text-anchor="end" class="f-mono" font-size="11" fill="{C_MUTED}">{tr.track(lbl, "mono-400")}</text>'
        for r, lbl in wd_labels
    )

    # Month labels (skip labels closer than 36px so adjacent short months never collide)
    month_svg: list[str] = []
    last_m = ""
    last_mx = -999.0
    for wi, w in enumerate(weeks):
        if not w["contributionDays"]:
            continue
        m = dt.date.fromisoformat(w["contributionDays"][0]["date"]).strftime("%b")
        mx = gx + wi * step
        if m != last_m and (mx - last_mx) >= 36:
            month_svg.append(
                f'<text x="{mx}" y="{gy - 12}" class="f-mono" font-size="11" fill="{C_MUTED}">{tr.track(m, "mono-400")}</text>'
            )
            last_m = m
            last_mx = mx
        elif m != last_m:
            last_m = m

    # Grid cells (16s loop: col-by-col drop in 0..55%, hold 55..82%, clear swell & vanish 82..96%)
    cells_svg: list[str] = []
    mask_rects: list[str] = []
    cell_anims: list[str] = []
    busiest_pos = (gx, gy)

    for wi, w in enumerate(weeks):
        col_x = gx + wi * step
        col_delay = (wi / max(len(weeks) - 1, 1)) * 7.2
        for di, d in enumerate(w["contributionDays"]):
            row_y = gy + di * step
            cnt = d["contributionCount"]
            col = heat_color(cnt, max_c)
            is_today = d["date"] == today_date
            if d["date"] == busiest["date"] and cnt == busiest["contributionCount"]:
                busiest_pos = (col_x, row_y)

            mask_rects.append(
                f'<rect x="{col_x:.1f}" y="{row_y:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="3.5" fill="#FFFFFF"/>'
            )
            if STATIC:
                pulse_cls = ' class="today-pulse"' if is_today else ""
                cells_svg.append(
                    f'<rect{pulse_cls} x="{col_x:.1f}" y="{row_y:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="3.5" fill="{col}"/>'
                )
            else:
                delay = col_delay + (6 - di) * 0.04
                cls = f"tc tc-{wi}" + (" today-pulse" if is_today else "")
                cells_svg.append(
                    f'<rect class="{cls}" x="{col_x:.1f}" y="{row_y:.1f}" width="{cell:.1f}" height="{cell:.1f}" '
                    f'rx="3.5" fill="{col}" style="animation-delay:{delay:.2f}s"/>'
                )

    # Gantry crane riding rail above grid (y=72..106)
    rail_x1 = gx - 8
    rail_x2 = gx + (len(weeks) - 1) * step + cell + 8
    crane_anim = (
        ""
        if STATIC
        else f'<animateTransform attributeName="transform" type="translate" '
        f'values="{gx},0;{gx + (len(weeks) - 1) * step},0;{gx + (len(weeks) - 1) * step},0;{gx},0" '
        f'keyTimes="0;0.48;0.82;1" dur="16s" repeatCount="indefinite"/>'
    )
    crane_svg = f"""
      <line x1="{rail_x1}" y1="76" x2="{rail_x2}" y2="76" stroke="#363A42" stroke-width="4" stroke-linecap="round"/>
      <g transform="translate({gx},0)">{crane_anim}
        <rect x="-12" y="68" width="24" height="14" rx="4" fill="{C_BUTTER}"/>
        <line x1="0" y1="82" x2="0" y2="96" stroke="{C_MUTED}" stroke-width="2"/>
        <path d="M-7,96 L0,93 L7,96 M-7,96 L-4,102 M7,96 L4,102" fill="none" stroke="{C_BUTTER}" stroke-width="2" stroke-linecap="round"/>
        <rect x="-5" y="96" width="10" height="8" rx="2" fill="{C_TANGERINE}"/>
      </g>
    """

    # Busiest day tooltip
    bx_pos, by_pos = busiest_pos
    b_txt = f"Peak: {busiest['contributionCount']} on {busiest['date']}"
    bt = tr.track(b_txt, "mono-400")
    bw = FM.measure(b_txt, "mono-400", 11) + 20
    tx_box = min(W - bw - 24, max(24, bx_pos - bw / 2 + 8))
    ty_box = max(84, by_pos - 34)
    tooltip_svg = (
        f'<rect x="{tx_box:.1f}" y="{ty_box:.1f}" width="{bw:.1f}" height="24" rx="6" fill="#16181C" stroke="{C_TANGERINE}"/>'
        f'<text x="{tx_box + 10:.1f}" y="{ty_box + 16:.1f}" class="f-mono" font-size="11" fill="{C_TANGERINE}">{bt}</text>'
    )

    # Legend
    leg_svg: list[str] = [f'<text x="{W - 220}" y="316" class="f-mono" font-size="11" fill="{C_MUTED}">{less_t}</text>']
    for i, hc in enumerate(HEAT_SCALE):
        leg_svg.append(f'<rect x="{W - 182 + i * 20}" y="304" width="14" height="14" rx="3" fill="{hc}"/>')
    leg_svg.append(f'<text x="{W - 56}" y="316" class="f-mono" font-size="11" fill="{C_MUTED}">{more_t}</text>')

    defs = f"""
      <mask id="tetrisMask">{"".join(mask_rects)}</mask>
      <linearGradient id="tetrisSweep" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
        <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.42"/>
        <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
      </linearGradient>
    """
    extra_css = """
      .tc{transform-box:fill-box;transform-origin:center;animation:tetrisDrop 16s cubic-bezier(.34,1.35,.64,1) infinite;}
      .today-pulse{stroke:#F3EEE6;stroke-width:1.8;animation:tetrisDrop 16s cubic-bezier(.34,1.35,.64,1) infinite, todayGlow 1.8s ease-in-out infinite;}
      .t-sweep{animation:tSweep 16s linear infinite;}
      @keyframes tetrisDrop{
        0%{opacity:0;transform:translateY(-56px) scale(0.8);}
        8%{opacity:1;transform:translateY(0) scale(1);}
        78%{opacity:1;transform:translateY(0) scale(1);}
        88%{opacity:1;transform:translateY(0) scale(1.22);}
        94%,100%{opacity:0;transform:translateY(0) scale(0.2);}
      }
      @keyframes todayGlow{0%,100%{stroke-opacity:1;}50%{stroke-opacity:0.3;}}
      @keyframes tSweep{0%,48%{transform:translateX(-240px);}72%,100%{transform:translateX(1400px);}}
    """
    sweep_layer = (
        ""
        if STATIC
        else f'<g mask="url(#tetrisMask)"><rect class="t-sweep" x="0" y="{gy}" width="180" height="150" fill="url(#tetrisSweep)"/></g>'
    )

    body = f"""
      <text x="38" y="44" class="f-bold" font-size="24" fill="{C_TEXT}">{title_t}</text>
      <text x="{W - 38}" y="42" text-anchor="end" class="f-mono" font-size="12" fill="{C_MUTED}">{sub_t}</text>
      <line x1="38" y1="58" x2="{W - 38}" y2="58" stroke="{C_BORDER}"/>
      {crane_svg}
      {"".join(month_svg)}
      {wd_svg}
      {"".join(cells_svg)}
      {sweep_layer}
      {tooltip_svg}
      {"".join(leg_svg)}
    """
    return svg_shell(W, H, tr, extra_css, defs, body, "Contribution Tetris")


# ==============================================================================
# Card 7: Last 60 Days 3D Extruded Activity Ribbon (1280 x 340)
# ==============================================================================


def render_activity_ribbon(data: dict[str, Any]) -> str:
    W, H = 1280, 340
    tr = CardTextTracker()
    days = [d for w in data["weeks"] for d in w["contributionDays"]][-60:]
    if not days:
        days = [{"date": "2026-12-01", "contributionCount": 1}] * 60
    max_c = max((d["contributionCount"] for d in days), default=1) or 1

    title_t = tr.track("Contribution Activity · Last 60 Days", "bricolage-700")
    sub_t = tr.track("3D EXTRUDED ACTIVITY RIBBON", "mono-400")

    base_y = 280
    dx, dy = 42, -26
    x0 = 90
    step_x = 18.0
    max_h = 152.0

    # Isometric floor grid
    floor_lines: list[str] = []
    for r in range(4):
        fy = base_y - r * (abs(dy) / 3.0)
        fx = x0 + r * (dx / 3.0)
        floor_lines.append(
            f'<line x1="{fx:.1f}" y1="{fy:.1f}" x2="{fx + 59 * step_x:.1f}" y2="{fy:.1f}" stroke="{C_BORDER}" stroke-width="1"/>'
        )
    for ci in range(0, 60, 6):
        fx = x0 + ci * step_x
        floor_lines.append(
            f'<line x1="{fx:.1f}" y1="{base_y}" x2="{fx + dx:.1f}" y2="{base_y + dy}" stroke="{C_BORDER}" stroke-width="1"/>'
        )

    front_pts: list[tuple[float, float]] = []
    roof_quads: list[str] = []
    peak_idx = 0
    for i, d in enumerate(days):
        h = (d["contributionCount"] / max_c) * max_h
        px = x0 + i * step_x
        py = base_y - h
        front_pts.append((px, py))
        if d["contributionCount"] >= days[peak_idx]["contributionCount"]:
            peak_idx = i

    for i in range(len(front_pts) - 1):
        x1, y1 = front_pts[i]
        x2, y2 = front_pts[i + 1]
        avg_h = ((base_y - y1) + (base_y - y2)) / (2 * max_h)
        # Shade roof quads butter -> tangerine by height
        r_c = int(255)
        g_c = int(212 - avg_h * 74)
        b_c = int(92 - avg_h * 31)
        qcol = rgb_to_hex(r_c, g_c, b_c)
        roof_quads.append(
            f'<polygon points="{x1:.1f},{y1:.1f} {x2:.1f},{y2:.1f} {x2 + dx:.1f},{y2 + dy:.1f} {x1 + dx:.1f},{y1 + dy:.1f}" '
            f'fill="{qcol}" stroke="{adjust_luminance(qcol, 0.85)}" stroke-width="0.6"/>'
        )

    front_poly = (
        f"M {x0},{base_y} "
        + " ".join(f"L {px:.1f},{py:.1f}" for px, py in front_pts)
        + f" L {front_pts[-1][0]:.1f},{base_y} Z"
    )
    ridge_path = "M " + " L ".join(f"{px:.1f},{py:.1f}" for px, py in front_pts)

    pk_x, pk_y = front_pts[peak_idx]
    pk_d = days[peak_idx]
    pk_str = f"Peak {pk_d['contributionCount']} ({pk_d['date'][5:]})"
    pk_t = tr.track(pk_str, "mono-400")
    pk_w = FM.measure(pk_str, "mono-400", 11) + 20

    defs = f"""
      <linearGradient id="ribFront" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="{C_TANGERINE}" stop-opacity="0.92"/>
        <stop offset="100%" stop-color="#2E1B12" stop-opacity="0.96"/>
      </linearGradient>
    """
    extra_css = (
        ""
        if STATIC
        else """
        .rib-rise{transform-origin:640px 280px;animation:ribGrow 1.4s cubic-bezier(.22,.85,.36,1) both;}
        @keyframes ribGrow{from{transform:scaleY(0.05);opacity:0;}to{transform:scaleY(1);opacity:1;}}
        """
    )

    rider_dot = (
        f'<circle cx="{pk_x:.1f}" cy="{pk_y:.1f}" r="5.5" fill="{C_TEXT}" stroke="{C_TANGERINE}" stroke-width="2.5"/>'
        if STATIC
        else f'<circle r="5.5" fill="{C_TEXT}" stroke="{C_TANGERINE}" stroke-width="2.5">'
        f'<animateMotion dur="6s" repeatCount="indefinite" path="{ridge_path}"/></circle>'
    )

    body = f"""
      <text x="38" y="44" class="f-bold" font-size="24" fill="{C_TEXT}">{title_t}</text>
      <text x="{W - 38}" y="42" text-anchor="end" class="f-mono" font-size="12" fill="{C_MUTED}">{sub_t}</text>
      <line x1="38" y1="58" x2="{W - 38}" y2="58" stroke="{C_BORDER}"/>
      {"".join(floor_lines)}
      <g class="rib-rise">
        {"".join(roof_quads)}
        <path d="{front_poly}" fill="url(#ribFront)"/>
        <path d="{ridge_path}" fill="none" stroke="{C_BUTTER}" stroke-width="2.2"/>
        {rider_dot}
      </g>
      <line x1="{pk_x:.1f}" y1="{pk_y - 26:.1f}" x2="{pk_x:.1f}" y2="{pk_y - 6:.1f}" stroke="{C_BUTTER}" stroke-width="1.5"/>
      <rect x="{min(W - pk_w - 24, max(30, pk_x - pk_w / 2)):.1f}" y="{max(66, pk_y - 52):.1f}" width="{pk_w:.1f}" height="24" rx="6" fill="#16181C" stroke="{C_BUTTER}"/>
      <text x="{min(W - pk_w - 24, max(30, pk_x - pk_w / 2)) + 10:.1f}" y="{max(66, pk_y - 52) + 16:.1f}" class="f-mono" font-size="11" fill="{C_BUTTER}">{pk_t}</text>
    """
    return svg_shell(W, H, tr, extra_css, defs, body, "Last 60 Days Contribution Activity")


# ==============================================================================
# Card 8: Trophy Cabinet (1280 x 330)
# ==============================================================================


def render_trophies(data: dict[str, Any]) -> str:
    W, H = 1280, 330
    tr = CardTextTracker()

    title_t = tr.track("Trophy Cabinet", "bricolage-700")
    sub_t = tr.track("AUTO-RANKED METALS · GOLD / SILVER / BRONZE", "mono-400")

    # (label, value, [bronze_min, silver_min, gold_min, max_target])
    specs = [
        ("Commits", data["commits"], [25, 150, 400, 600]),
        ("Stars", data["stars"], [1, 10, 50, 80]),
        ("PRs", data["prs"], [1, 10, 30, 50]),
        ("Repos", data["repos"], [3, 8, 18, 25]),
        ("Followers", data["followers"], [1, 10, 30, 50]),
        ("Issues", data["issues"], [1, 8, 25, 40]),
        ("Years", data["years"], [1, 2, 4, 6]),
    ]

    defs = """
      <linearGradient id="metalGold" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#B07A18"/><stop offset="35%" stop-color="#FFE68A"/>
        <stop offset="65%" stop-color="#FFD45C"/><stop offset="100%" stop-color="#9A6610"/>
      </linearGradient>
      <linearGradient id="metalSilver" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#7B808A"/><stop offset="35%" stop-color="#F5F7FA"/>
        <stop offset="65%" stop-color="#C9CFD8"/><stop offset="100%" stop-color="#6A6F78"/>
      </linearGradient>
      <linearGradient id="metalBronze" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#7C4426"/><stop offset="35%" stop-color="#F2AA7B"/>
        <stop offset="65%" stop-color="#D47E4A"/><stop offset="100%" stop-color="#69361B"/>
      </linearGradient>
      <radialGradient id="spotGrad" cx="50%" cy="0%" r="85%">
        <stop offset="0%" stop-color="#FFD45C" stop-opacity="0.22"/>
        <stop offset="100%" stop-color="#FFD45C" stop-opacity="0"/>
      </radialGradient>
    """

    items_svg: list[str] = []
    for idx, (lbl, val, th) in enumerate(specs):
        cx = 114 + idx * 175
        if val >= th[2]:
            metal, rank, mcol = "url(#metalGold)", "S", C_BUTTER
        elif val >= th[1]:
            metal, rank, mcol = "url(#metalSilver)", "A", "#D9DEE6"
        else:
            metal, rank, mcol = "url(#metalBronze)", "B", C_TANGERINE

        pct = min(1.0, max(0.08, val / th[3]))
        lt = tr.track(lbl, "bricolage-500")
        rt = tr.track(rank, "bricolage-800")
        vt = tr.track(str(val), "mono-400")

        float_cls = "" if STATIC else f' class="tr-float tr-f-{idx % 3}"'
        items_svg.append(
            f'<polygon points="{cx - 46},74 {cx + 46},74 {cx + 68},254 {cx - 68},254" fill="url(#spotGrad)"/>'
            f'<g{float_cls}>'
            # Trophy handles + cup + stem
            f'<path d="M{cx - 26},122 C{cx - 42},122 {cx - 42},150 {cx - 22},150" fill="none" stroke="{metal}" stroke-width="4.5" stroke-linecap="round"/>'
            f'<path d="M{cx + 26},122 C{cx + 42},122 {cx + 42},150 {cx + 22},150" fill="none" stroke="{metal}" stroke-width="4.5" stroke-linecap="round"/>'
            f'<path d="M{cx - 28},112 H{cx + 28} L{cx + 20},160 C{cx + 16},176 {cx - 16},176 {cx - 20},160 Z" fill="{metal}"/>'
            f'<rect x="{cx - 6}" y="172" width="12" height="22" fill="{metal}"/>'
            f'<ellipse cx="{cx}" cy="196" rx="22" ry="6" fill="{metal}"/>'
            f'<text x="{cx}" y="148" text-anchor="middle" class="f-xbold" font-size="22" fill="{C_BG}">{rt}</text>'
            f"</g>"
            # 3D Pedestal
            f'<polygon points="{cx - 46},224 {cx + 46},224 {cx + 56},236 {cx - 56},236" fill="#23262C"/>'
            f'<rect x="{cx - 56}" y="236" width="112" height="20" rx="4" fill="#181A1F" stroke="{C_BORDER}"/>'
            f'<text x="{cx}" y="276" text-anchor="middle" class="f-med" font-size="14" fill="{C_TEXT}">{lt}</text>'
            f'<text x="{cx}" y="294" text-anchor="middle" class="f-mono" font-size="11.5" fill="{mcol}">{vt}</text>'
            f'<rect x="{cx - 42}" y="302" width="84" height="5" rx="2.5" fill="#1C1E22"/>'
            f'<rect x="{cx - 42}" y="302" width="{84 * pct:.1f}" height="5" rx="2.5" fill="{mcol}"/>'
        )

    extra_css = """
      .tr-float{animation:trFloat 3.4s ease-in-out infinite;}
      .tr-f-1{animation-delay:.5s;}.tr-f-2{animation-delay:1s;}
      @keyframes trFloat{0%,100%{transform:translateY(0);}50%{transform:translateY(-6px);}}
    """
    body = f"""
      <text x="38" y="44" class="f-bold" font-size="24" fill="{C_TEXT}">{title_t}</text>
      <text x="{W - 38}" y="42" text-anchor="end" class="f-mono" font-size="12" fill="{C_MUTED}">{sub_t}</text>
      <line x1="38" y1="60" x2="{W - 38}" y2="60" stroke="{C_BORDER}"/>
      {"".join(items_svg)}
    """
    return svg_shell(W, H, tr, extra_css, defs, body, "GitHub Trophy Cabinet")


# ==============================================================================
# Card 9: GitHub Achievements Hexagons (1280 x 290)
# ==============================================================================


def draw_achievement_glyph(glyph: str, cx: float, cy: float, col: str) -> str:
    if glyph == "shark":
        return f'<path d="M{cx - 18},{cy + 12} Q{cx - 4},{cy - 22} {cx + 12},{cy - 18} Q{cx + 4},{cy - 2} {cx + 18},{cy + 12} Z" fill="{col}"/>'
    if glyph == "bolt":
        return f'<polygon points="{cx + 4},{cy - 20} {cx - 12},{cy + 2} {cx},{cy + 2} {cx - 5},{cy + 20} {cx + 14},{cy - 4} {cx + 2},{cy - 4}" fill="{col}"/>'
    if glyph == "dice":
        return (
            f'<rect x="{cx - 15}" y="{cy - 15}" width="30" height="30" rx="6" fill="none" stroke="{col}" stroke-width="2.6"/>'
            f'<circle cx="{cx - 6}" cy="{cy - 6}" r="2.8" fill="{col}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="2.8" fill="{col}"/>'
            f'<circle cx="{cx + 6}" cy="{cy + 6}" r="2.8" fill="{col}"/>'
        )
    if glyph == "pair":
        return (
            f'<circle cx="{cx - 8}" cy="{cy - 6}" r="6.5" fill="{col}"/>'
            f'<circle cx="{cx + 8}" cy="{cy - 4}" r="6.5" fill="{col}" opacity="0.82"/>'
            f'<path d="M{cx - 18},{cy + 14} a10,9 0 0,1 20,0 Z" fill="{col}"/>'
            f'<path d="M{cx - 2},{cy + 14} a10,9 0 0,1 20,0 Z" fill="{col}" opacity="0.82"/>'
        )
    return (
        f'<polygon points="{cx},{cy - 20} {cx + 5.5},{cy - 6} {cx + 20},{cy - 6} {cx + 8},{cy + 3} '
        f'{cx + 12.5},{cy + 18} {cx},{cy + 9} {cx - 12.5},{cy + 18} {cx - 8},{cy + 3} {cx - 20},{cy - 6} {cx - 5.5},{cy - 6}" fill="{col}"/>'
    )


def render_achievements(achs: list[dict[str, str]], is_sample: bool) -> str:
    W, H = 1280, 290
    tr = CardTextTracker()
    title_t = tr.track("GitHub Achievements", "bricolage-700")
    sub_lbl = "SAMPLE ACHIEVEMENTS (NO PUBLIC BADGES YET)" if is_sample else "LIVE FROM GITHUB ACHIEVEMENTS"
    sub_t = tr.track(sub_lbl, "mono-400")

    hex_svg: list[str] = []
    n = len(achs)
    spacing = (W - 140) / max(n, 1)
    for idx, ac in enumerate(achs):
        cx = 70 + spacing * (idx + 0.5)
        cy = 158
        r = 56
        pts = " ".join(
            f"{cx + r * math.cos(math.radians(60 * k - 30)):.1f},{cy + r * math.sin(math.radians(60 * k - 30)):.1f}"
            for k in range(6)
        )
        col = ac["color"]
        tt = tr.track(ac["title"], "bricolage-500")
        tier_t = tr.track(ac["tier"], "mono-400")
        cls = "" if STATIC else f' class="hex-badge hex-b-{idx}"'
        hex_svg.append(
            f'<g{cls} style="transform-origin:{cx:.1f}px {cy}px">'
            f'<polygon points="{pts}" fill="#17191E" stroke="{col}" stroke-width="3"/>'
            f"{draw_achievement_glyph(ac['glyph'], cx, cy, col)}"
            f'<rect x="{cx + 24:.1f}" y="{cy + 24}" width="34" height="22" rx="11" fill="{col}"/>'
            f'<text x="{cx + 41:.1f}" y="{cy + 39}" text-anchor="middle" class="f-mono" font-size="11.5" fill="{C_BG}">{tier_t}</text>'
            f"</g>"
            f'<text x="{cx:.1f}" y="250" text-anchor="middle" class="f-med" font-size="15" fill="{C_TEXT}">{tt}</text>'
        )

    extra_css = """
      .hex-badge{animation:hexFlip 9s ease-in-out infinite;}
      .hex-b-1{animation-delay:1.5s;}.hex-b-2{animation-delay:3s;}.hex-b-3{animation-delay:4.5s;}.hex-b-4{animation-delay:6s;}
      @keyframes hexFlip{0%,75%{transform:scaleX(1);}84%{transform:scaleX(0.1);}93%,100%{transform:scaleX(1);}}
    """
    body = f"""
      <text x="38" y="44" class="f-bold" font-size="24" fill="{C_TEXT}">{title_t}</text>
      <text x="{W - 38}" y="42" text-anchor="end" class="f-mono" font-size="12" fill="{C_MUTED}">{sub_t}</text>
      <line x1="38" y1="60" x2="{W - 38}" y2="60" stroke="{C_BORDER}"/>
      {"".join(hex_svg)}
    """
    return svg_shell(W, H, tr, extra_css, "", body, "GitHub Achievements")


# ==============================================================================
# Card 10: Competitive Programming 4 Solid Cards (1280 x 260)
# ==============================================================================


def render_competitive() -> str:
    W, H = 1280, 260
    tr = CardTextTracker()
    title_t = tr.track("Competitive Programming", "bricolage-700")
    sub_t = tr.track("PROBLEM SOLVING & CONTEST PLATFORMS", "mono-400")

    defs = """
      <linearGradient id="cardShine" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
        <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.32"/>
        <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
      </linearGradient>
    """
    cards_svg: list[str] = []
    cw, ch = 286, 156
    gap = 18
    x_start = 41

    for idx, p in enumerate(PROFILE_CONFIG["platforms"]):
        cx = x_start + idx * (cw + gap)
        cy = 82
        col = p["color"]
        nt = tr.track(p["name"], "bricolage-700")
        ht = tr.track(p["handle"], "mono-400")
        ct = tr.track(p["count"], "bricolage-800")
        mt = tr.track(p["metric"], "mono-400")

        clip_id = f"cpClip{idx}"
        defs += f'<clipPath id="{clip_id}"><rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="16"/></clipPath>\n'

        shine_el = (
            ""
            if STATIC
            else f'<rect class="cp-shine" x="{cx - 120}" y="{cy - 20}" width="90" height="{ch + 40}" fill="url(#cardShine)" transform="rotate(18 {cx} {cy})"/>'
        )
        cls = "" if STATIC else f' class="cp-float cp-f-{idx}"'
        cards_svg.append(
            f'<a href="{esc(p["url"])}" target="_blank" rel="noopener">'
            f'<g{cls}>'
            f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="16" fill="{col}"/>'
            f'<g clip-path="url(#{clip_id})">'
            f'<g opacity="0.14">{icon_path_el(p["slug"], cx + cw - 96, cy + 28, 108, C_BG)}</g>'
            f"{shine_el}</g>"
            f'{icon_path_el(p["slug"], cx + 18, cy + 18, 22, C_BG)}'
            f'<text x="{cx + 48}" y="{cy + 34}" class="f-bold" font-size="18" fill="{C_BG}">{nt}</text>'
            f'<text x="{cx + 18}" y="{cy + 58}" class="f-mono" font-size="11.5" fill="#2A2B30">{ht}</text>'
            f'<text x="{cx + 18}" y="{cy + 106}" class="f-xbold" font-size="38" fill="{C_BG}">{ct}</text>'
            f'<text x="{cx + 18}" y="{cy + 126}" class="f-mono" font-size="11" fill="#2A2B30">{mt}</text>'
            f'<rect x="{cx + 18}" y="{cy + 137}" width="{cw - 36}" height="5" rx="2.5" fill="rgba(15,16,18,0.2)"/>'
            f'<rect x="{cx + 18}" y="{cy + 137}" width="{(cw - 36) * p["pct"]:.1f}" height="5" rx="2.5" fill="{C_BG}"/>'
            f"</g></a>"
        )

    extra_css = """
      .cp-float{animation:cpFloat 4s ease-in-out infinite;}
      .cp-f-1{animation-delay:.6s;}.cp-f-2{animation-delay:1.2s;}.cp-f-3{animation-delay:1.8s;}
      .cp-shine{animation:cpShine 6s ease-in-out infinite;}
      @keyframes cpFloat{0%,100%{transform:translateY(0);}50%{transform:translateY(-4px);}}
      @keyframes cpShine{0%,60%{transform:translateX(-80px);}85%,100%{transform:translateX(380px);}}
    """
    body = f"""
      <text x="38" y="44" class="f-bold" font-size="24" fill="{C_TEXT}">{title_t}</text>
      <text x="{W - 38}" y="42" text-anchor="end" class="f-mono" font-size="12" fill="{C_MUTED}">{sub_t}</text>
      <line x1="38" y1="60" x2="{W - 38}" y2="60" stroke="{C_BORDER}"/>
      {"".join(cards_svg)}
    """
    return svg_shell(W, H, tr, extra_css, defs, body, "Competitive Programming")


# ==============================================================================
# Card 11: Pinned Projects Solid Cards (1280 x 310)
# ==============================================================================


def render_projects() -> str:
    W, H = 1280, 310
    tr = CardTextTracker()
    title_t = tr.track("Pinned Projects", "bricolage-700")
    sub_t = tr.track("CLICK ANY CARD TO OPEN REPOSITORY", "mono-400")

    cards_svg: list[str] = []
    cw, ch = 286, 204
    gap = 18
    x_start = 41

    for idx, pr in enumerate(PROFILE_CONFIG["projects"]):
        cx = x_start + idx * (cw + gap)
        cy = 82
        col = pr["color"]
        nt = tr.track(pr["name"], "bricolage-700")
        pub_t = tr.track("Public", "mono-400")
        wrapped = FM.wrap_text(f"{pr['desc1']} {pr['desc2']}", "bricolage-500", 12.5, 248)[:3]
        desc_els = "".join(
            f'<text x="{cx + 18}" y="{cy + 72 + li * 20}" class="f-med" font-size="12.5" fill="#18191D">{tr.track(ln, "bricolage-500")}</text>'
            for li, ln in enumerate(wrapped)
        )
        lt = tr.track(pr["lang"], "mono-400")
        lw = FM.measure(pr["lang"], "mono-400", 11) + 20

        tech_chips: list[str] = []
        tx = cx + 18 + lw + 10
        for slug in pr["tech"][:4]:
            tech_chips.append(
                f'<circle cx="{tx + 11}" cy="{cy + 174}" r="11" fill="{C_BG}"/>'
                f'{icon_path_el(slug, tx + 4, cy + 167, 14, col)}'
            )
            tx += 26

        cards_svg.append(
            f'<a href="{esc(pr["url"])}" target="_blank" rel="noopener">'
            f'<g class="proj-card">'
            f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="16" fill="{col}"/>'
            f'<text x="{cx + 18}" y="{cy + 34}" class="f-bold" font-size="17" fill="{C_BG}">{nt}</text>'
            f'<rect x="{cx + cw - 72}" y="{cy + 16}" width="54" height="22" rx="11" fill="none" stroke="{C_BG}" stroke-width="1.3"/>'
            f'<text x="{cx + cw - 45}" y="{cy + 31}" text-anchor="middle" class="f-mono" font-size="10.5" fill="{C_BG}">{pub_t}</text>'
            f"{desc_els}"
            f'<rect x="{cx + 18}" y="{cy + 162}" width="{lw:.1f}" height="24" rx="12" fill="{C_BG}"/>'
            f'<text x="{cx + 18 + lw / 2:.1f}" y="{cy + 178}" text-anchor="middle" class="f-mono" font-size="11" fill="{col}">{lt}</text>'
            f"{''.join(tech_chips)}"
            f"</g></a>"
        )

    extra_css = ".proj-card{transition:transform .2s ease;}.proj-card:hover{transform:translateY(-3px);}"
    body = f"""
      <text x="38" y="44" class="f-bold" font-size="24" fill="{C_TEXT}">{title_t}</text>
      <text x="{W - 38}" y="42" text-anchor="end" class="f-mono" font-size="12" fill="{C_MUTED}">{sub_t}</text>
      <line x1="38" y1="60" x2="{W - 38}" y2="60" stroke="{C_BORDER}"/>
      {"".join(cards_svg)}
    """
    return svg_shell(W, H, tr, extra_css, "", body, "Pinned GitHub Projects")


# ==============================================================================
# Card 12: 7 Link Buttons + Typewriter Footer (1280 x 250)
# ==============================================================================


def render_footer_links() -> str:
    W, H = 1280, 110
    tr = CardTextTracker()

    footer_msg = "Thanks for stopping by — let's build something that scales."
    ft = tr.track(footer_msg, "mono-400")
    fw = FM.measure(footer_msg, "mono-400", 17)

    fx = (W - fw) / 2.0
    defs = ""
    if not STATIC:
        defs = (
            f'<clipPath id="ftClip"><rect x="{fx:.1f}" y="34" width="{fw + 8:.1f}" height="38">'
            f'<animate attributeName="width" values="0;{fw + 8:.1f};{fw + 8:.1f};0" '
            f'keyTimes="0;0.45;0.88;1" dur="9s" repeatCount="indefinite"/>'
            f"</rect></clipPath>"
        )

    extra_css = """
      .ft-cur{animation:ftBlink .75s steps(1,end) infinite;}
      @keyframes ftBlink{0%,49%{opacity:1;}50%,100%{opacity:0;}}
    """
    clip_attr = "" if STATIC else ' clip-path="url(#ftClip)"'
    cur_anim = (
        ""
        if STATIC
        else f'<animate attributeName="x" values="{fx:.1f};{fx + fw + 8:.1f};{fx + fw + 8:.1f};{fx:.1f}" '
        f'keyTimes="0;0.45;0.88;1" dur="9s" repeatCount="indefinite"/>'
    )
    body = f"""
      <text x="{fx:.1f}" y="61" class="f-mono" font-size="17" fill="{C_TANGERINE}"{clip_attr}>{ft}</text>
      <rect class="ft-cur" x="{fx + fw + 8 if STATIC else fx:.1f}" y="44" width="10" height="20" rx="2" fill="{C_TANGERINE}">{cur_anim}</rect>
    """
    return svg_shell(W, H, tr, extra_css, defs, body, "Profile Footer")


# ==============================================================================
# Individual Link Button Cards (7 x 172x64 for README 13.4% row)
# ==============================================================================


def render_readme_buttons() -> dict[str, str]:
    # Note: Card 12 already renders all 7 link buttons + footer, AND we also emit
    # individual button SVGs if README lays out 7 buttons at 13.4% width each!
    out: dict[str, str] = {}
    for idx, lnk in enumerate(PROFILE_CONFIG["links"]):
        W, H = 172, 64
        tr = CardTextTracker()
        lt = tr.track(lnk["label"], "bricolage-700")
        acc = lnk["accent"]
        extra_css = (
            ""
            if STATIC
            else f".btn-glow{{animation:bgPulse 2.6s ease-in-out {idx * 0.25:.2f}s infinite;}}"
            f"@keyframes bgPulse{{0%,100%{{opacity:0.55;}}50%{{opacity:1;}}}}"
        )
        body = f"""
          {icon_path_el(lnk["slug"], 16, 20, 22, acc)}
          <text x="48" y="37" class="f-bold" font-size="16" fill="{C_TEXT}">{lt}</text>
          <rect class="btn-glow" x="16" y="56" width="140" height="3.5" rx="1.75" fill="{acc}"/>
        """
        out[f"btn-{lnk['slug']}.svg"] = svg_shell(W, H, tr, extra_css, "", body, lnk["label"])
    return out


# ==============================================================================
# Entry Point
# ==============================================================================


def main() -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    data = fetch_github_data(USERNAME)
    achs, ach_sample = fetch_achievements(USERNAME)
    avatar_im = fetch_avatar_image(USERNAME)

    cards = {
        "01-header.svg": render_header(data, avatar_im),
        "02-about.svg": render_about_chat(avatar_im),
        "03-tech-stack.svg": render_tech_stack(),
        "04a-stats.svg": render_stats_half(data),
        "04b-languages.svg": render_languages_half(data),
        "05-streak.svg": render_streak(data),
        "06-tetris.svg": render_tetris(data),
        "07-activity.svg": render_activity_ribbon(data),
        "08-trophies.svg": render_trophies(data),
        "09-achievements.svg": render_achievements(achs, ach_sample),
        "10-competitive.svg": render_competitive(),
        "11-projects.svg": render_projects(),
        "12-footer.svg": render_footer_links(),
    }
    cards.update(render_readme_buttons())

    for fname, svg in cards.items():
        (CARDS_DIR / fname).write_text(svg, encoding="utf-8")

    print(
        f"Rendered {len(cards)} SVG cards into {CARDS_DIR} "
        f"(STATIC={int(STATIC)}, sample_github={data['is_sample']}, sample_ach={ach_sample})"
    )


if __name__ == "__main__":
    main()
