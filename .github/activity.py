"""Draw the public GitHub calendar using only the Python standard library."""
from datetime import date, timedelta
from pathlib import Path
import re
import sys
from collections import Counter
from html import escape
import json
import os
from urllib.request import Request, urlopen


def github(path):
    headers = {"User-Agent": "SpyHolder-profile"}
    if os.getenv("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    with urlopen(Request("https://api.github.com/" + path, headers=headers), timeout=30) as response:
        return json.load(response)


def language_totals():
    totals = Counter()
    if len(sys.argv) > 2:
        for file in Path(sys.argv[2]).glob("*.json"):
            totals.update(json.loads(file.read_text(encoding="utf8")))
    else:
        page_no = 1
        while True:
            repos = github(f"users/SpyHolder/repos?type=owner&per_page=100&page={page_no}")
            for repo in repos:
                if not repo["fork"] and not repo["private"]:
                    totals.update(github(f"repos/{repo['full_name']}/languages"))
            if len(repos) < 100:
                break
            page_no += 1
    if not totals:
        raise ValueError("No language data, preserving previous snapshot")
    return totals

url = "https://github.com/users/SpyHolder/contributions"
if len(sys.argv) > 1:
    page = Path(sys.argv[1]).read_text(encoding="utf8")
else:
    with urlopen(url, timeout=30) as response:
        page = response.read().decode()

days = {date.fromisoformat(day): int(level) for day, level in re.findall(
    r'data-date="([\d-]+)"[^>]*data-level="([0-4])"', page)}
if len(days) < 360:
    raise ValueError("Incomplete contribution calendar, preserving last snapshot")

end = max(days)
start = end - timedelta(days=25 * 7 + (end.weekday() + 1) % 7)
counts = {key: int(n.replace(",", "")) if n != "No" else 0
          for key, n in re.findall(r'<tool-tip[^>]* for="(contribution-day-[^"]+)"[^>]*>\s*(No|[\d,]+) contributions? on', page)}
by_date = {date.fromisoformat(day): counts[key] for day, key in re.findall(
    r'data-date="([\d-]+)"[^>]* id="(contribution-day-[^"]+)"', page)}
weekly = [0] * 26
active = streak = longest = 0
for day in sorted(days):
    if day < start:
        continue
    count = by_date[day]
    weekly[(day - start).days // 7] += count
    active += count > 0
    streak = streak + 1 if count else 0
    longest = max(longest, streak)
colors = ["#332c52", "#73599a", "#b475ae", "#f3918e", "#ffd08f"]
totals = language_totals()
total = sum(totals.values())
languages = totals.most_common(5)
if len(totals) > 5:
    languages.append(("Other", total - sum(size for _, size in languages)))
palette = ["#77dfcc", "#ff997f", "#bd96ff", "#ffd08f", "#81acff", "#b6accf"]
ratio = active / ((end - start).days + 1)
svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 574" width="860" height="574">',
       '<title>SpyHolder’s GitHub activity and public repository languages</title>',
       '<g font-family="Arial, sans-serif" fill="#d1c4e9" font-size="17">',
       '<g fill="#191631" stroke="#514265" stroke-width="1.5">',
       '<rect x="1" y="1" width="426" height="220" rx="16"/>',
       '<rect x="439" y="1" width="420" height="220" rx="16"/>',
       '<rect x="1" y="233" width="858" height="340" rx="16"/></g>',
       '<g font-size="21" font-weight="bold" fill="#ffd08f">',
       '<text x="23" y="36">Ikhsan’s GitHub Stats</text>',
       '<text x="461" y="36">Most Used Languages</text></g>',
       f'<text x="23" y="60" font-size="14">{start:%d %b %Y} – {end:%d %b %Y}</text>',
       '<text x="461" y="60" font-size="14">By code size · Public repositories excluding forks</text>']
metrics = [("Contributions", sum(weekly), "M2 9H16M6 5H12V13H6Z"),
           ("Active days", active, "M2 4H16V16H2ZM2 8H16M6 2V6M12 2V6"),
           ("Longest streak", f"{longest}d", "M10 1L3 10H8L7 17L15 7H10Z"),
           ("Best week", max(weekly), "M3 16V10M9 16V3M15 16V7")]
for i, (label, value, path) in enumerate(metrics):
    y = 94 + 33 * i
    svg.append(f'<path transform="translate(23 {y-15})" d="{path}" fill="none" stroke="#bd96ff" stroke-linejoin="round" stroke-linecap="round" stroke-width="2"/>')
    svg.append(f'<text x="52" y="{y}" fill="#eee7ff">{label}</text>')
    svg.append(f'<text x="247" y="{y}" text-anchor="end" font-weight="bold" fill="#77dfcc">{value}</text>')
arc = 2 * 3.14159265 * 51
svg.extend(['<circle cx="342" cy="136" r="51" fill="none" stroke="#393055" stroke-width="8"/>',
            f'<circle cx="342" cy="136" r="51" fill="none" stroke="#77dfcc" stroke-width="8" transform="rotate(-90 342 136)" stroke-dasharray="{arc*ratio:.3f} {arc:.3f}"/>',
            f'<text x="342" y="136" text-anchor="middle" font-size="25" font-weight="bold" fill="#77dfcc">{ratio:.0%}</text>',
            '<text x="342" y="155" text-anchor="middle" font-size="13">days active</text>'])
left = 462
for i, (name, size) in enumerate(languages):
    width = 374 * size / total
    x, y = 468 + 198 * (i // 3), 126 + 34 * (i % 3)
    svg.append(f'<rect x="{left:.2f}" y="80" width="{width:.2f}" height="12" fill="{palette[i]}"/>')
    left += width
    svg.append(f'<circle cx="{x}" cy="{y-5}" r="6" fill="{palette[i]}"/>')
    svg.append(f'<text x="{x+13}" y="{y}" font-size="15" fill="#eee7ff">{escape(name)}</text>')
    svg.append(f'<text x="{x+169}" y="{y}" font-size="15" text-anchor="end" fill="{palette[i]}">{size/total:.1%}</text>')
svg.append('<g transform="translate(0 184)">')
for row, name in [(1,"Mon"),(3,"Wed"),(5,"Fri")]:
    svg.append(f'<text x="29" y="{99+row*26}">{name}</text>')
for week in range(26):
    x = 88 + week * 29
    first = start + timedelta(weeks=week)
    if first.day <= 7 or (week == 0 and first.day < 18):
        svg.append(f'<text x="{x}" y="70">{first:%b}</text>')
    for row in range(7):
        day = first + timedelta(days=row)
        if day <= end:
            svg.append(f'<rect x="{x}" y="{82+26*row}" width="24" height="22" rx="4" fill="{colors[days[day]]}"/>')
svg.append('<text x="30" y="289" fill="#fff1d5">Weekly contributions</text><text x="584" y="289">Less</text>')
for i, color in enumerate(colors):
    svg.append(f'<rect x="{636+i*27}" y="273" width="21" height="17" rx="3" fill="{color}"/>')
svg.append('<text x="780" y="289">More</text></g>')
for week, count in enumerate(weekly):
    height = max(2, round(68 * count / max(1, max(weekly))))
    color = "#ffbd91" if count and count == max(weekly) else "#78d7cc" if count else "#514265"
    svg.append(f'<rect x="{88+week*29}" y="{551-height}" width="24" height="{height}" rx="2" fill="{color}"/>')
svg.append('</g></svg>')
Path("asset/github-stats.svg").write_text("\n".join(svg)+"\n", encoding="utf8")
