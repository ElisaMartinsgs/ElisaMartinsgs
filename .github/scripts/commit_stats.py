#!/usr/bin/env python3
"""Gera o painel de commits (preto e branco) a partir do calendario de contribuicoes do GitHub.

Uso no GitHub Actions:  GITHUB_USER=... GITHUB_TOKEN=... python commit_stats.py dist
Teste local com dados falsos:  DEMO=1 python commit_stats.py dist
"""
import datetime as dt
import json
import os
import random
import sys
import urllib.request
from html import escape

MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

_F = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110", "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 10001 11001 10101 10011 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
    "-": "00000 00000 00000 11111 00000 00000 00000", ".": "00000 00000 00000 00000 00000 01100 01100",
    "/": "00001 00010 00010 00100 01000 01000 10000", "_": "00000 00000 00000 00000 00000 00000 11111",
    ">": "01000 00100 00010 00001 00010 00100 01000", "<": "00010 00100 01000 10000 01000 00100 00010",
    "!": "00100 00100 00100 00100 00100 00000 00100", ":": "00000 01100 01100 00000 01100 01100 00000",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}
FONT = {k: v.split() for k, v in _F.items()}


def pixel_text(s, x, y, px, fill="#fff", extra=""):
    """Texto em fonte pixel 5x7 desenhado como um unico <path>."""
    parts, cx = [], x
    for ch in s.upper():
        for r, row in enumerate(FONT.get(ch, FONT[" "])):
            for c, bit in enumerate(row):
                if bit == "1":
                    parts.append(f"M{cx + c * px:g} {y + r * px:g}h{px:g}v{px:g}h-{px:g}z")
        cx += 6 * px
    return f'<path d="{"".join(parts)}" fill="{fill}" {extra}/>'


def pixel_width(s, px):
    return len(s) * 6 * px - px


def fetch(login, token):
    query = ("query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{"
             "totalContributions weeks{contributionDays{date contributionCount}}}}}}")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "commit-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        raise SystemExit(f"Erro da API do GitHub: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    return cal["totalContributions"], days


def demo_days():
    random.seed(7)
    end = dt.date.today()
    days = []
    for i in range(364, -1, -1):
        d = end - dt.timedelta(days=i)
        boost = 4 if d.month in (10, 11) else 1
        c = random.choice([0] * 6 + [1, 2, 3] * boost) if i > 0 else 2
        days.append((d.isoformat(), c))
    return sum(c for _, c in days), days


MESES = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"]


def compute(days):
    days = sorted(days)
    counts = [c for _, c in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    i = len(counts) - 1
    if i >= 0 and counts[i] == 0:  # hoje ainda sem commit nao quebra a sequencia
        i -= 1
    current = 0
    while i >= 0 and counts[i] > 0:
        current += 1
        i -= 1
    active = sum(1 for c in counts if c > 0)

    last = dt.date.fromisoformat(days[-1][0])
    keys = []
    y, m = last.year, last.month
    for _ in range(12):
        keys.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    keys.reverse()
    monthly = {k: 0 for k in keys}
    for d, c in days:
        dd = dt.date.fromisoformat(d)
        if (dd.year, dd.month) in monthly:
            monthly[(dd.year, dd.month)] += c
    return current, longest, active, [(MESES[m - 1], monthly[(y, m)]) for y, m in keys]


def render(total, current, longest, active, months, updated):
    W, H = 900, 330
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
         f'aria-label="Estatisticas de commits: {total} contribuicoes nos ultimos 12 meses">',
         "<style>"
         ".cur{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
         "</style>",
         f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="12" fill="#000" stroke="#fff" stroke-width="2"/>',
         f'<text x="28" y="38" font-family="{MONO}" font-size="13" fill="#8a8a8a">&gt; git log --stats --since=12.meses <tspan class="cur" fill="#fff">█</tspan></text>',
         f'<text x="{W-28}" y="38" text-anchor="end" font-family="{MONO}" font-size="11" letter-spacing="2" fill="#8a8a8a">ATIVIDADE NO GITHUB</text>',
         f'<line x1="28" y1="54" x2="{W-28}" y2="54" stroke="#262626" stroke-width="1"/>']

    stats = [(total, "CONTRIBUIÇÕES NO ANO"), (current, "SEQUÊNCIA ATUAL (DIAS)"),
             (longest, "MAIOR SEQUÊNCIA (DIAS)"), (active, "DIAS COM ATIVIDADE")]
    for idx, (val, label) in enumerate(stats):
        bx, by = 28 + (idx % 2) * 182, 72 + (idx // 2) * 120
        o.append(f'<rect x="{bx}" y="{by}" width="170" height="108" rx="8" fill="#0a0a0a" stroke="#2a2a2a"/>')
        o.append(pixel_text(str(val), bx + 16, by + 22, 5))
        o.append(f'<text x="{bx+16}" y="{by+88}" font-family="{MONO}" font-size="9.5" letter-spacing="1.2" fill="#9a9a9a">{escape(label)}</text>')

    cx0, cx1, base, top = 420, W - 28, 282, 112
    o.append(f'<text x="{cx0}" y="86" font-family="{MONO}" font-size="10.5" letter-spacing="2" fill="#9a9a9a">COMMITS POR MÊS</text>')
    for f in (0.25, 0.5, 0.75, 1.0):
        gy = base - (base - top) * f
        o.append(f'<line x1="{cx0}" y1="{gy:.1f}" x2="{cx1}" y2="{gy:.1f}" stroke="#1c1c1c" stroke-dasharray="3 4"/>')
    o.append(f'<line x1="{cx0}" y1="{base}" x2="{cx1}" y2="{base}" stroke="#3a3a3a" stroke-width="2"/>')
    peak = max((v for _, v in months), default=0) or 1
    slot = (cx1 - cx0) / len(months)
    for i, (lab, v) in enumerate(months):
        x = cx0 + i * slot + (slot - 22) / 2
        h = round((base - top) * v / peak / 4) * 4  # altura em degraus de 4px (visual pixel)
        if v > 0:
            h = max(h, 4)
            fill = "#fff" if v == peak else "#bdbdbd"
            o.append(f'<rect class="bar" style="animation-delay:{i*70}ms" x="{x:.1f}" y="{base-h}" width="22" height="{h}" fill="{fill}"/>')
            o.append(f'<text x="{x+11:.1f}" y="{base-h-7}" text-anchor="middle" font-family="{MONO}" font-size="10" fill="#cfcfcf">{v}</text>')
        else:
            o.append(f'<rect x="{x:.1f}" y="{base-2}" width="22" height="2" fill="#2a2a2a"/>')
        o.append(f'<text x="{x+11:.1f}" y="{base+18}" text-anchor="middle" font-family="{MONO}" font-size="10" fill="#8a8a8a">{lab}</text>')

    o.append(f'<text x="{W-28}" y="{H-12}" text-anchor="end" font-family="{MONO}" font-size="9" fill="#555">atualizado em {updated}</text>')
    o.append("</svg>")
    return "\n".join(o)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "dist"
    os.makedirs(out, exist_ok=True)
    if os.environ.get("DEMO"):
        total, days = demo_days()
    else:
        total, days = fetch(os.environ["GITHUB_USER"], os.environ["GITHUB_TOKEN"])
    current, longest, active, months = compute(days)
    updated = dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).strftime("%d/%m/%Y %H:%M")
    with open(os.path.join(out, "commit-stats.svg"), "w", encoding="utf-8") as f:
        f.write(render(total, current, longest, active, months, updated))
    print(f"commit-stats.svg gerado: {total} contribuicoes, sequencia atual {current}, maior {longest}")


if __name__ == "__main__":
    main()
