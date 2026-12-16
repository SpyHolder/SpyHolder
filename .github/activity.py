"""Draw the public GitHub calendar using only the Python standard library."""
from datetime import date, timedelta
from pathlib import Path
import re
import sys
from urllib.request import urlopen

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
svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 472" width="860" height="472">',
       '<rect width="860" height="472" rx="18" fill="#191631"/>',
       '<g font-family="Arial, sans-serif" fill="#d1c4e9" font-size="17">',
       '<text x="30" y="34" font-weight="bold" fill="#fff1d5">Contribution overview</text>',
       f'<text x="830" y="34" text-anchor="end">{start:%d %b %Y} – {end:%d %b %Y}</text>']
metrics = [(sum(weekly), "Contributions"), (active, "Active days"),
           (longest, "Longest streak (days)"), (max(weekly), "Best week (total)")]
for i, (value, caption) in enumerate(metrics):
    x = 27 + i * 204
    svg.append(f'<rect x="{x}" y="51" width="194" height="82" rx="10" fill="#302750"/>')
    svg.append(f'<text x="{x+15}" y="89" font-size="32" font-weight="bold" fill="#ffd08f">{value}</text>')
    svg.append(f'<text x="{x+15}" y="116" font-size="16">{caption}</text>')
svg.append('<g transform="translate(0 82)">')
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
    svg.append(f'<rect x="{88+week*29}" y="{449-height}" width="24" height="{height}" rx="2" fill="{color}"/>')
svg.append('</g></svg>')
Path("asset/activity.svg").write_text("\n".join(svg)+"\n", encoding="utf8")
