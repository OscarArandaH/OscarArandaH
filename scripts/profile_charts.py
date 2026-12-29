import json
import os
import re
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

USER = "OscarArandaH"
BG, FG = "#272822", "#f8f8f2"
COLORS = ["#a6e22e", "#66d9ef", "#f92672", "#ae81ff", "#fd971f", "#e6db74"]

def fetch(url, token=""):
    headers = {"User-Agent": "profile-charts"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request(url, headers=headers), timeout=30) as response:
        return response.read().decode()

def text(x, y, label, size=14):
    return f'<text x="{x}" y="{y}" font-size="{size}">{escape(label)}</text>'

def square(x, y, color):
    return f'<rect x="{x}" y="{y}" width="10" height="10" rx="2" fill="{color}"/>'

def save(path, width, height, label, body):
    Path(path).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img"><title>{label}</title>'
        f'<rect width="100%" height="100%" rx="14" fill="{BG}"/>'
        f'<g fill="{FG}" font-family="system-ui,sans-serif">{body}</g></svg>\n',
        encoding="utf-8",
    )

def calendar():
    html = fetch(f"https://github.com/users/{USER}/contributions")
    days = sorted(set(re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="([0-4])"', html)))
    if not 350 <= len(days) <= 380:
        raise ValueError(f"Unexpected calendar size: {len(days)}")
    start = date.fromisoformat(days[0][0])
    levels = ["#3e3d32", "#526022", "#718c25", "#8bb82b", COLORS[0]]
    months = "ene feb mar abr may jun jul ago sep oct nov dic".split()
    body = text(22, 29, "Contribuciones · último año", 19)
    last_month_x = -100
    for stamp, level in days:
        day = date.fromisoformat(stamp)
        index = (day - start).days + (start.weekday() + 1) % 7
        x = 35 + (index // 7) * 14
        if day.day <= 7 and x - last_month_x >= 36 and x < 755:
            body += text(x, 54, months[day.month - 1], 11)
            last_month_x = x
        body += square(x, 64 + (index % 7) * 14, levels[int(level)])
    body += text(22, 184, "Actividad pública de GitHub", 12)
    body += text(635, 184, "Menos", 11)
    body += "".join(square(674 + i * 14, 175, c) for i, c in enumerate(levels))
    body += text(749, 184, "Más", 11)
    save("profile-calendar.svg", 800, 200, "Calendario de contribuciones", body)

LANGUAGE_SOURCES = (
    ("DEIUsach", "PROFILE_LANGUAGE_TOKEN"),
    (USER, "PROFILE_LANGUAGE_TOKEN_PERSONAL"),
    ("FelipeGCapot", "PROFILE_LANGUAGE_TOKEN_OCR"),
    ("regacad", "PROFILE_LANGUAGE_TOKEN_SIAC"),
)


def language_repositories(owner, token):
    api = "https://api.github.com"
    if token:
        endpoint = f"{api}/user/repos?affiliation=owner,collaborator,organization_member"
    elif owner == USER:
        endpoint = f"{api}/users/{owner}/repos?type=owner"
    else:
        return

    page = 1
    while True:
        batch = json.loads(fetch(f"{endpoint}&per_page=100&page={page}", token))
        for repo in batch:
            if repo["owner"]["login"].casefold() == owner.casefold():
                yield repo
        if len(batch) < 100:
            break
        page += 1


def languages():
    counts = Counter()
    seen = set()
    for owner, secret in LANGUAGE_SOURCES:
        token = os.getenv(secret, "")
        source_count = 0
        for repo in language_repositories(owner, token):
            if repo["id"] in seen or repo["fork"] or repo["archived"] or not repo["language"]:
                continue
            seen.add(repo["id"])
            counts[repo["language"]] += 1
            source_count += 1
        print(f"{owner}: {source_count} repositories included")
    if not counts:
        print("No repositories with language data. Keeping the previous language chart.")
        return
    total = counts.total()
    groups = counts.most_common(5)
    remaining = total - sum(n for _, n in groups)
    if remaining:
        groups.append(("Otros", remaining))
    body = text(22, 31, "Lenguajes principales por repositorio", 17)
    offset = 0
    for i, (label, count) in enumerate(groups):
        pct = count / total * 100
        color = COLORS[i]
        body += (f'<circle cx="94" cy="118" r="54" fill="none" stroke="{color}" '
                 f'stroke-width="18" pathLength="100" stroke-dasharray="{pct} {100-pct}" '
                 f'stroke-dashoffset="{-offset}" transform="rotate(-90 94 118)"/>')
        body += square(181, 56 + i * 22, color)
        body += text(202, 66 + i * 22, f"{label} · {pct:.1f} %")
        offset += pct
    body += text(22, 209, "Un lenguaje principal por repositorio accesible", 12)
    save("profile-languages.svg", 455, 229, "Distribución de lenguajes por repositorio", body)

if __name__ == "__main__":
    calendar()
    languages()
