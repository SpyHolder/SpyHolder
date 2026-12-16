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
active = sum(level > 0 for day, level in days.items() if day >= start)
colors = ["#332c52", "#73599a", "#b475ae", "#f3918e", "#ffd08f"]
svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 308" width="860" height="308">',
       '<rect width="860" height="308" rx="18" fill="#191631"/>',
       '<g font-family="Arial, sans-serif" fill="#d1c4e9" font-size="17">',
       f'<text x="30" y="39" font-size="21" font-weight="bold" fill="#ffd08f">{active} active days</text>',
       f'<text x="830" y="39" text-anchor="end">{start:%d %b %Y} – {end:%d %b %Y}</text>']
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
svg.append('<text x="30" y="289">Public contributions</text><text x="584" y="289">Less</text>')
for i, color in enumerate(colors):
    svg.append(f'<rect x="{636+i*27}" y="273" width="21" height="17" rx="3" fill="{color}"/>')
svg.append('<text x="780" y="289">More</text></g></svg>')
Path("asset/activity.svg").write_text("\n".join(svg)+"\n", encoding="utf8")
