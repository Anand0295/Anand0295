#!/usr/bin/env python3
"""Render animated SVG profile cards for Anand0295 from data/contributions.json."""

from __future__ import annotations

import base64
import html
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "contributions.json"
FONTS_DIR = ROOT / "fonts"
CARDS_DIR = ROOT / "cards"
STATIC = os.environ.get("STATIC", "0") == "1"

# Dark terminal / code-editor palette
BG_CANVAS = "#0D1117"
BG_HEADER = "#161B22"
BG_SURFACE = "#131922"
BORDER = "#30363D"
BORDER_SUBTLE = "#21262D"
INK = "#E6EDF3"
INK_MUTED = "#8B949E"
INK_DIM = "#6E7681"

BLUE = "#58A6FF"
BLUE_BRIGHT = "#79C0FF"
GREEN = "#3FB950"
AMBER = "#D29922"
PURPLE = "#A371F7"
RED = "#F85149"

GRAPH_LEVELS = [
    "#161B22",  # 0
    "#0C2D6B",  # 1
    "#1158C7",  # 2
    "#388BFD",  # 3
    "#79C0FF",  # 4
]


def load_font_css() -> str:
    """Return @font-face rules with base64-encoded subset WOFF fonts."""
    specs = [
        ("Inter", 400, "Inter-400.woff"),
        ("Inter", 600, "Inter-600.woff"),
        ("Inter", 700, "Inter-700.woff"),
        ("JetBrains Mono", 400, "JetBrainsMono-400.woff"),
        ("JetBrains Mono", 600, "JetBrainsMono-600.woff"),
    ]
    rules = []
    for family, weight, filename in specs:
        b64 = base64.b64encode((FONTS_DIR / filename).read_bytes()).decode("ascii")
        rules.append(
            f"@font-face{{font-family:'{family}';font-weight:{weight};"
            f"font-style:normal;src:url(data:font/woff;base64,{b64}) format('woff');}}"
        )
    return "\n".join(rules)


BASE_CSS = """
.sans { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }
.mono { font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace; }
.static-only { display: none; }
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation: none !important;
    transition: none !important;
  }
  .anim-reveal, .anim-row, .anim-bar, .anim-sq, .anim-tile, .anim-pop {
    opacity: 1 !important;
    transform: none !important;
  }
  .anim-only { display: none !important; }
  .static-only { display: inline !important; }
}
"""


def svg_wrap(width: int, height: int, css: str, body: str, defs: str = "") -> str:
    """Wrap SVG body with embedded fonts, styles, and optional defs."""
    font_css = load_font_css()
    static_css = ""
    if STATIC:
        static_css = """
*, *::before, *::after { animation: none !important; transition: none !important; }
.anim-reveal, .anim-row, .anim-bar, .anim-sq, .anim-tile, .anim-pop { opacity: 1 !important; transform: none !important; }
.anim-only { display: none !important; }
.static-only { display: inline !important; }
"""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" fill="none" role="img">\n'
        f"<defs>\n{defs}\n</defs>\n"
        f"<style>\n{font_css}\n{BASE_CSS}\n{css}\n{static_css}\n</style>\n"
        f"{body}\n</svg>\n"
    )


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def window_chrome(width: int, height: int, title: str, right_label: str = "") -> str:
    """Render shared dark code-editor card frame + header bar."""
    right_el = ""
    if right_label:
        right_el = (
            f'<text x="{width - 18}" y="22" text-anchor="end" '
            f'class="mono" font-size="11" fill="{INK_DIM}">{esc(right_label)}</text>'
        )
    return (
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" '
        f'fill="{BG_CANVAS}" stroke="{BORDER}"/>\n'
        f'<path d="M1 12.5 A11.5 11.5 0 0 1 12.5 1 H{width - 12.5} A11.5 11.5 0 0 1 {width - 1} 12.5 V34 H1 Z" '
        f'fill="{BG_HEADER}"/>\n'
        f'<line x1="1" y1="34" x2="{width - 1}" y2="34" stroke="{BORDER_SUBTLE}"/>\n'
        f'<circle cx="20" cy="17.5" r="4.5" fill="#FF5F56"/>\n'
        f'<circle cx="35" cy="17.5" r="4.5" fill="#FFBD2E"/>\n'
        f'<circle cx="50" cy="17.5" r="4.5" fill="#27C93F"/>\n'
        f'<text x="68" y="21.5" class="mono" font-size="11.5" fill="{INK_MUTED}">{esc(title)}</text>\n'
        f"{right_el}"
    )


def render_hero(data: dict) -> str:
    """Render cards/hero.svg: name with blue shine, bio, stack pills, and terminal dict."""
    w, h = 840, 248
    defs = f"""
    <linearGradient id="nameShine" x1="-1" y1="0" x2="1" y2="0" gradientUnits="objectBoundingBox">
      <stop offset="0%" stop-color="{INK}"/>
      <stop offset="38%" stop-color="{INK}"/>
      <stop offset="50%" stop-color="{BLUE_BRIGHT}"/>
      <stop offset="62%" stop-color="{INK}"/>
      <stop offset="100%" stop-color="{INK}"/>
      {'' if STATIC else '<animateTransform attributeName="gradientTransform" type="translate" from="-1 0" to="2 0" dur="4.5s" begin="0.8s" repeatCount="indefinite"/>'}
    </linearGradient>
    """
    css = """
    @keyframes riseIn {
      from { opacity: 0; transform: translateY(10px); }
      to   { opacity: 1; transform: translateY(0); }
    }
    @keyframes rowPrint {
      from { opacity: 0; transform: translateX(-4px); }
      to   { opacity: 1; transform: translateX(0); }
    }
    @keyframes dotPulse {
      0%, 100% { opacity: 1; r: 4; }
      50%      { opacity: 0.45; r: 5.5; }
    }
    .anim-reveal { opacity: 0; animation: riseIn 0.55s cubic-bezier(0.22, 1, 0.36, 1) forwards; }
    .d1 { animation-delay: 0.08s; }
    .d2 { animation-delay: 0.20s; }
    .d3 { animation-delay: 0.34s; }
    .d4 { animation-delay: 0.48s; }
    .anim-row { opacity: 0; animation: rowPrint 0.24s ease-out forwards; }
    .dot-pulse { animation: dotPulse 2.4s ease-in-out infinite; }
    """

    code_lines = [
        ("anand = {", INK),
        ('  "role": "AI & Data Analytics",', BLUE_BRIGHT),
        ('  "focus": ["Med AI", "Quant", "NLP"],', GREEN),
        ('  "ml": ["PyTorch", "scikit-learn"],', PURPLE),
        ('  "apps": ["Python", "Streamlit"],', AMBER),
        ('  "data": ["SQL", "Pandas", "Power BI"],', BLUE),
        ('  "learning": ["DL", "GenAI"],', INK_MUTED),
        ('  "location": "India"', INK_MUTED),
        ("}", INK),
    ]
    code_svg = []
    for idx, (line, color) in enumerate(code_lines):
        delay = 0.22 + idx * 0.055
        y = 74 + idx * 17.5
        code_svg.append(
            f'<text x="520" y="{y:.1f}" class="mono anim-row" '
            f'style="animation-delay:{delay:.3f}s" font-size="11" fill="{color}">{esc(line)}</text>'
        )

    pills = ["Python", "SQL", "PyTorch", "scikit-learn", "Streamlit", "Power BI"]
    pill_svg = []
    px = 28
    for p in pills:
        pw = len(p) * 6.6 + 16
        pill_svg.append(
            f'<rect x="{px:.1f}" y="192" width="{pw:.1f}" height="24" rx="6" fill="{BG_HEADER}" stroke="{BORDER}"/>'
            f'<text x="{px + pw / 2:.1f}" y="208" text-anchor="middle" class="mono" font-size="10.5" fill="{INK_MUTED}">{esc(p)}</text>'
        )
        px += pw + 6

    body = f"""
    {window_chrome(w, h, "anand.py — Anand0295", f"{data['totalContributions']} contributions / yr")}
    <g class="anim-reveal d1">
      <circle cx="33" cy="64" r="4" fill="{GREEN}" class="dot-pulse"/>
      <text x="45" y="68" class="mono" font-size="11.5" font-weight="600" letter-spacing="0.8" fill="{GREEN}">AI &amp; DATA ANALYTICS DEVELOPER · INDIA</text>
    </g>
    <g class="anim-reveal d2">
      <text x="28" y="122" class="sans" font-size="48" font-weight="700" letter-spacing="-1.2" fill="url(#nameShine)">Anand</text>
      <text x="184" y="122" class="mono" font-size="16" font-weight="600" fill="{BLUE}">@Anand0295</text>
    </g>
    <g class="anim-reveal d3">
      <text x="28" y="156" class="sans" font-size="14.5" fill="{INK_MUTED}">Building clinical Med AI, Quant trading &amp; NLP pipelines in Python.</text>
    </g>
    <g class="anim-reveal d4">
      {''.join(pill_svg)}
    </g>
    <rect x="504" y="50" width="312" height="176" rx="8" fill="{BG_SURFACE}" stroke="{BORDER_SUBTLE}"/>
    {''.join(code_svg)}
    """
    return svg_wrap(w, h, css, body, defs)


def level_for_count(count: int, max_count: int) -> int:
    if count <= 0:
        return 0
    if max_count <= 4:
        return min(4, count)
    ratio = count / max_count
    if ratio < 0.12:
        return 1
    if ratio < 0.30:
        return 2
    if ratio < 0.60:
        return 3
    return 4


def render_graph(data: dict) -> str:
    """Render cards/graph.svg: 53-week brand-blue contribution graph."""
    w, h = 840, 188
    weeks = data["weeks"][-53:]
    all_counts = [d["contributionCount"] for wk in weeks for d in wk["contributionDays"]]
    # Use 95th percentile-ish cap so a 187-commit spike doesn't flatten normal days
    nonzero = sorted(c for c in all_counts if c > 0)
    scale_max = nonzero[int(len(nonzero) * 0.85)] if nonzero else 1

    css = """
    @keyframes sqPop {
      from { opacity: 0; transform: scale(0.35); }
      to   { opacity: 1; transform: scale(1); }
    }
    .anim-sq {
      opacity: 0;
      transform-box: fill-box;
      transform-origin: center;
      animation: sqPop 0.30s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }
    """

    start_x = 46
    start_y = 66
    cell = 11.5
    gap = 3.2
    step = cell + gap

    squares = []
    month_labels = []
    last_month = ""
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    for col_idx, wk in enumerate(weeks):
        x = start_x + col_idx * step
        days = wk["contributionDays"]
        if days:
            ym = days[0]["date"][:7]
            m_num = int(days[0]["date"][5:7])
            if ym != last_month and col_idx < len(weeks) - 2:
                last_month = ym
                month_labels.append(
                    f'<text x="{x:.1f}" y="56" class="mono" font-size="10" fill="{INK_DIM}">{month_names[m_num - 1]}</text>'
                )
        for day in days:
            row = day["weekday"]
            y = start_y + row * step
            cnt = day["contributionCount"]
            lvl = level_for_count(cnt, scale_max)
            fill = GRAPH_LEVELS[lvl]
            stroke = f' stroke="{BORDER_SUBTLE}" stroke-width="0.6"' if lvl == 0 else ""
            delay = 0.65 + col_idx * 0.012 + row * 0.004
            squares.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.5" '
                f'fill="{fill}"{stroke} class="anim-sq" style="animation-delay:{delay:.3f}s"/>'
            )

    day_labels = [
        (1, "Mon"),
        (3, "Wed"),
        (5, "Fri"),
    ]
    day_svg = [
        f'<text x="16" y="{start_y + r * step + 9.5:.1f}" class="mono" font-size="9.5" fill="{INK_DIM}">{lbl}</text>'
        for r, lbl in day_labels
    ]

    legend_x = w - 134
    legend_svg = [f'<text x="{legend_x - 32}" y="174" class="mono" font-size="9.5" fill="{INK_DIM}">Less</text>']
    for i, col in enumerate(GRAPH_LEVELS):
        lx = legend_x + i * 14
        legend_svg.append(
            f'<rect x="{lx}" y="165" width="10" height="10" rx="2" fill="{col}" stroke="{BORDER_SUBTLE}" stroke-width="0.5"/>'
        )
    legend_svg.append(f'<text x="{legend_x + 76}" y="174" class="mono" font-size="9.5" fill="{INK_DIM}">More</text>')

    updated = data["updatedAt"][:10]
    body = f"""
    {window_chrome(w, h, "contributions.svg — last 53 weeks", f"{data['totalContributions']} contributions · updated {updated}")}
    {''.join(month_labels)}
    {''.join(day_svg)}
    {''.join(squares)}
    <text x="16" y="174" class="mono" font-size="10" fill="{INK_MUTED}">Busiest day: {esc(data['busiestDay']['date'])} ({data['busiestDay']['count']} commits)</text>
    {''.join(legend_svg)}
    """
    return svg_wrap(w, h, css, body)


def render_activity(data: dict) -> str:
    """Render cards/activity.svg: 12-month bar chart + streak/active/busiest stats."""
    w, h = 840, 224
    months = data["months"]
    max_m = max((m["count"] for m in months), default=1) or 1
    best_idx = max(range(len(months)), key=lambda i: months[i]["count"])

    css = """
    @keyframes barGrow {
      from { transform: scaleY(0); opacity: 0.2; }
      to   { transform: scaleY(1); opacity: 1; }
    }
    @keyframes popIn {
      from { opacity: 0; transform: translateY(6px); }
      to   { opacity: 1; transform: translateY(0); }
    }
    .anim-bar {
      transform-box: fill-box;
      transform-origin: bottom;
      transform: scaleY(0);
      animation: barGrow 0.6s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }
    .anim-pop {
      opacity: 0;
      animation: popIn 0.35s ease-out forwards;
    }
    """

    chart_x = 32
    base_y = 178
    max_bar_h = 104
    bar_w = 28
    bar_gap = 13

    bars_svg = [
        f'<line x1="{chart_x - 4}" y1="{base_y}" x2="{chart_x + len(months) * (bar_w + bar_gap) - bar_gap + 4}" '
        f'y2="{base_y}" stroke="{BORDER}"/>'
    ]

    for i, m in enumerate(months):
        bx = chart_x + i * (bar_w + bar_gap)
        cnt = m["count"]
        bh = max(4.0, (cnt / max_m) * max_bar_h) if cnt > 0 else 3.0
        by = base_y - bh
        is_best = i == best_idx
        fill = BLUE if is_best else "#263142"
        delay = 1.25 + i * 0.045
        bars_svg.append(
            f'<rect x="{bx}" y="{by:.1f}" width="{bar_w}" height="{bh:.1f}" rx="4" '
            f'fill="{fill}" class="anim-bar" style="animation-delay:{delay:.3f}s"/>'
        )
        bars_svg.append(
            f'<text x="{bx + bar_w / 2:.1f}" y="{base_y + 16}" text-anchor="middle" '
            f'class="mono" font-size="10" fill="{BLUE_BRIGHT if is_best else INK_DIM}">{esc(m["label"])}</text>'
        )
        if is_best:
            pop_delay = delay + 0.42
            bars_svg.append(
                f'<text x="{bx + bar_w / 2:.1f}" y="{by - 8:.1f}" text-anchor="middle" '
                f'class="mono anim-pop" style="animation-delay:{pop_delay:.3f}s" '
                f'font-size="11.5" font-weight="600" fill="{BLUE_BRIGHT}">{cnt}</text>'
            )

    # Right stats panel
    sx = 548
    stats = [
        ("TOTAL CONTRIBUTIONS", f"{data['totalContributions']}", BLUE_BRIGHT),
        ("ACTIVE DAYS", f"{data['activeDays']} / 365", GREEN),
        ("CURRENT / BEST STREAK", f"{data['currentStreak']}d / {data['longestStreak']}d", AMBER),
        ("BUSIEST DAY", f"{data['busiestDay']['count']} ({data['busiestDay']['date'][5:]})", PURPLE),
    ]
    stats_svg = [
        f'<rect x="{sx}" y="48" width="268" height="156" rx="8" fill="{BG_SURFACE}" stroke="{BORDER_SUBTLE}"/>'
    ]
    for idx, (label, val, col) in enumerate(stats):
        sy = 72 + idx * 36
        if idx > 0:
            stats_svg.append(f'<line x1="{sx + 14}" y1="{sy - 16}" x2="{sx + 254}" y2="{sy - 16}" stroke="{BORDER_SUBTLE}"/>')
        stats_svg.append(
            f'<text x="{sx + 14}" y="{sy}" class="mono" font-size="9.5" fill="{INK_DIM}">{esc(label)}</text>'
            f'<text x="{sx + 254}" y="{sy + 1}" text-anchor="end" class="mono" font-size="12.5" font-weight="600" fill="{col}">{esc(val)}</text>'
        )

    body = f"""
    {window_chrome(w, h, "activity.py — monthly cadence & streaks", "best month highlighted")}
    <text x="32" y="58" class="mono" font-size="10.5" font-weight="600" fill="{INK_MUTED}">MONTHLY CONTRIBUTIONS</text>
    {''.join(bars_svg)}
    {''.join(stats_svg)}
    """
    return svg_wrap(w, h, css, body)


def render_tile(
    filename: str,
    index_label: str,
    title: str,
    subtitle: str,
    target_val: int,
    unit: str,
    accent: str,
    delay_s: float,
) -> None:
    """Render one of the 3 linked world tiles with swing-in, SMIL count-up, pulse ring, and shine."""
    w, h = 272, 160
    defs = f"""
    <linearGradient id="shine-{index_label}" x1="-1" y1="0" x2="1" y2="0.4">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="45%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="50%" stop-color="#ffffff" stop-opacity="0.10"/>
      <stop offset="55%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
      {'' if STATIC else f'<animateTransform attributeName="gradientTransform" type="translate" from="-1.5 0" to="2.5 0" dur="5.2s" begin="{delay_s + 1.0:.2f}s" repeatCount="indefinite"/>'}
    </linearGradient>
    <clipPath id="clip-{index_label}">
      <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="11"/>
    </clipPath>
    """
    css = f"""
    @keyframes tileSwing {{
      0%   {{ opacity: 0; transform: translateY(20px) rotate(-2deg); }}
      65%  {{ opacity: 1; transform: translateY(-3px) rotate(0.4deg); }}
      100% {{ opacity: 1; transform: translateY(0) rotate(0deg); }}
    }}
    @keyframes ringPulse {{
      0%   {{ r: 5; opacity: 0.75; }}
      100% {{ r: 17; opacity: 0; }}
    }}
    @keyframes arrowNudge {{
      0%, 100% {{ transform: translateX(0); }}
      50%      {{ transform: translateX(4px); }}
    }}
    .anim-tile {{
      opacity: 0;
      transform-box: fill-box;
      transform-origin: center;
      animation: tileSwing 0.65s cubic-bezier(0.22, 1, 0.36, 1) {delay_s:.2f}s forwards;
    }}
    .pulse-ring {{ animation: ringPulse 2.6s ease-out {delay_s + 0.6:.2f}s infinite; }}
    .arrow-nudge {{ animation: arrowNudge 2.2s ease-in-out {delay_s + 0.8:.2f}s infinite; }}
    """

    # 18 SMIL <set> frames for count-up from 0 to target_val
    frames_svg = []
    if not STATIC:
        steps = 18
        step_dur = 0.036
        for i in range(steps + 1):
            val = round(target_val * (i / steps))
            begin = delay_s + 0.18 + i * step_dur
            dur_attr = f'dur="{step_dur:.3f}s"' if i < steps else ""
            vis = "hidden"
            frames_svg.append(
                f'<text x="20" y="106" class="mono anim-only" font-size="34" font-weight="600" '
                f'fill="{INK}" visibility="{vis}">{val}'
                f'<set attributeName="visibility" to="visible" begin="{begin:.3f}s" {dur_attr} fill="freeze"/>'
                f"</text>"
            )

    body = f"""
    <g class="anim-tile">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="{BG_CANVAS}" stroke="{BORDER}"/>
      <rect x="1" y="1" width="{w - 2}" height="3" rx="1.5" fill="{accent}" clip-path="url(#clip-{index_label})"/>
      <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="11" fill="url(#shine-{index_label})" clip-path="url(#clip-{index_label})"/>
      <circle cx="{w - 26}" cy="28" r="4" fill="{accent}"/>
      <circle cx="{w - 26}" cy="28" r="5" stroke="{accent}" stroke-width="1.5" class="pulse-ring"/>
      <text x="20" y="32" class="mono" font-size="10.5" font-weight="600" fill="{accent}">{esc(index_label)} / {esc(title)}</text>
      {''.join(frames_svg)}
      <text x="20" y="106" class="mono static-only" font-size="34" font-weight="600" fill="{INK}">{target_val}</text>
      <text x="{24 + len(str(target_val)) * 21}" y="106" class="mono" font-size="12" fill="{INK_DIM}">{esc(unit)}</text>
      <text x="20" y="136" class="sans" font-size="12.5" fill="{INK_MUTED}">{esc(subtitle)}</text>
      <text x="{w - 22}" y="137" text-anchor="end" class="mono arrow-nudge" font-size="14" fill="{accent}">→</text>
    </g>
    """
    out = CARDS_DIR / filename
    out.write_text(svg_wrap(w, h, css, body, defs), encoding="utf-8")


def render_repo_card(
    filename: str,
    name: str,
    badge: str,
    desc1: str,
    desc2: str,
    lang: str,
    lang_color: str,
    meta: str,
    delay_s: float,
) -> None:
    """Render one featured repository card."""
    w, h = 414, 142
    css = f"""
    @keyframes repoIn {{
      from {{ opacity: 0; transform: translateY(10px); }}
      to   {{ opacity: 1; transform: translateY(0); }}
    }}
    .anim-reveal {{
      opacity: 0;
      animation: repoIn 0.5s cubic-bezier(0.22, 1, 0.36, 1) {delay_s:.2f}s forwards;
    }}
    """
    body = f"""
    <g class="anim-reveal">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="{BG_CANVAS}" stroke="{BORDER}"/>
      <rect x="18" y="20" width="8" height="8" rx="2" fill="{lang_color}"/>
      <text x="34" y="28" class="mono" font-size="13.5" font-weight="600" fill="{BLUE_BRIGHT}">{esc(name)}</text>
      <rect x="{w - 18 - len(badge) * 6.8 - 16:.1f}" y="14" width="{len(badge) * 6.8 + 16:.1f}" height="20" rx="6" fill="{BG_HEADER}" stroke="{BORDER_SUBTLE}"/>
      <text x="{w - 26}" y="27.5" text-anchor="end" class="mono" font-size="10" fill="{INK_MUTED}">{esc(badge)}</text>
      <text x="18" y="60" class="sans" font-size="13" fill="{INK_MUTED}">{esc(desc1)}</text>
      <text x="18" y="79" class="sans" font-size="13" fill="{INK_MUTED}">{esc(desc2)}</text>
      <line x1="18" y1="104" x2="{w - 18}" y2="104" stroke="{BORDER_SUBTLE}"/>
      <circle cx="23" cy="121" r="4" fill="{lang_color}"/>
      <text x="33" y="125" class="mono" font-size="11" fill="{INK_MUTED}">{esc(lang)}</text>
      <text x="{w - 18}" y="125" text-anchor="end" class="mono" font-size="11" fill="{INK_DIM}">{esc(meta)}  →</text>
    </g>
    """
    (CARDS_DIR / filename).write_text(svg_wrap(w, h, css, body), encoding="utf-8")


def main() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    CARDS_DIR.mkdir(parents=True, exist_ok=True)

    (CARDS_DIR / "hero.svg").write_text(render_hero(data), encoding="utf-8")
    (CARDS_DIR / "graph.svg").write_text(render_graph(data), encoding="utf-8")
    (CARDS_DIR / "activity.svg").write_text(render_activity(data), encoding="utf-8")

    # 3 linked world tiles
    render_tile("tile-ml.svg", "01", "AI & ML APPS", "Med AI · Space AI · Streamlit", 12, "apps", BLUE, 1.75)
    render_tile("tile-quant.svg", "02", "QUANT & FINTECH", "NSE Swing · Risk · Credit", 5, "repos", GREEN, 1.90)
    render_tile("tile-nlp.svg", "03", "NLP & LEARNING", "NLP · Deep Learning · GenAI", 45, "commits", AMBER, 2.05)

    # 4 featured repo cards (most advanced Med AI + core NLP + Python Quant)
    render_repo_card(
        "repo-brain.svg",
        "Brain_Bleed_Detection_CT",
        "Med AI",
        "Intracranial hemorrhage multi-label detection on 25,000+",
        "RSNA head CT exams using 3-window HU & patient splits.",
        "Python / Jupyter",
        BLUE,
        "Live Streamlit",
        2.25,
    )
    render_repo_card(
        "repo-echonet.svg",
        "EchoNet_Ejection_Fraction",
        "Med AI",
        "Left-ventricular ejection fraction prediction across 10,030",
        "EchoNet-Dynamic ultrasound videos using R(2+1)D-18 CNN.",
        "Python / Jupyter",
        PURPLE,
        "Live Streamlit",
        2.35,
    )
    render_repo_card(
        "repo-nlp.svg",
        "NLP",
        "Learning",
        "Natural Language Processing experiments, text preprocessing,",
        "and classification pipelines with an interactive web app.",
        "Python / Jupyter",
        AMBER,
        "45 commits",
        2.45,
    )
    render_repo_card(
        "repo-nse.svg",
        "nse-swing-paper-trader",
        "Quant",
        "NSE swing trading paper-trader and quantitative strategy",
        "execution engine built in Python.",
        "Python",
        GREEN,
        "13 commits",
        2.55,
    )

    print(f"Rendered 10 SVG cards into {CARDS_DIR} (STATIC={int(STATIC)})")


if __name__ == "__main__":
    main()
