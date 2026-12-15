"""Render the profile owner's rolling GitHub contribution calendar as a standalone SVG."""
import json
import os
import subprocess
from datetime import date, timedelta
from pathlib import Path

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""
COLORS = ('#2a223e', '#72439e', '#c4508b', '#ff795c', '#ffcf70')
BINS = (1, 2, 4, 8)
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()


def calendar():
    owner = os.getenv('GITHUB_REPOSITORY_OWNER', 'ParampreetSingh23')
    raw = subprocess.check_output(['gh', 'api', 'graphql', '-f', 'query=' + QUERY,
                                   '-f', 'login=' + owner], timeout=45)
    response = json.loads(raw)
    if response.get('errors'):
        raise RuntimeError(response['errors'])
    data = response['data']['user']['contributionsCollection']['contributionCalendar']
    days = [(date.fromisoformat(d['date']), d['contributionCount'])
            for week in data['weeks'] for d in week['contributionDays']]
    if (not 365 <= len(days) <= 373 or sum(n for _, n in days) != data['totalContributions']
            or any(day != days[0][0] + timedelta(days=i) for i, (day, _) in enumerate(days))):
        raise ValueError('Incomplete GitHub calendar. Keeping the last successful image.')
    return days


def streaks(counts):
    """An unfinished day doesn't break yesterday's streak. Best is for this window."""
    current = best = 0
    for n in counts if counts[-1] else counts[:-1]:
        current = current + 1 if n else 0
        best = max(best, current)
    return current, best


# Original pixel icons. The flame's lower edge is fixed while its tip flickers.
ICONS = [
    '<path fill="#bf9af7" d="M0 18h12V9h6V3h12v6h6v9h12v6H36v9h-6v6H18v-6h-6v-9H0Z"/>'
    '<path fill="#241738" d="M18 9h12v24H18Z"/>',
    '<path fill="#ee72a1" d="M0 6h9V0h6v6h18V0h6v6h9v36H0Z"/>'
    '<path fill="#261730" d="M5 16h38v21H5Z"/>'
    '<path fill="#ffadde" d="M11 21h6v5h-6zm10 0h6v5h-6zm10 0h6v5h-6zM11 29h6v5h-6zm10 0h6v5h-6z"/>',
    '<g class="fire"><path fill="#ff6446" d="M5 34V18h5v5h5V12h5V0h6v5h5v7h5v10h4v-6h4v19h-5v6h-6v4H15v-4h-5v-7Z"/>'
    '<path fill="#ffba51" d="M14 39V28h5v-6h5v-7h4v10h5v5h3v9h-5v6H19v-6Z"/>'
    '<path fill="#fff2aa" d="M21 45V34h4v-5h3v7h3v9Z"/></g>',
    '<path fill="#ffd07b" d="M10 1h28v5h10v16h-6v5h-9v5h-6v7h10v5H11v-5h10v-7h-6v-5H6v-5H0V6h10ZM5 11v7h5v4h4v-5h-4v-6Zm38 0h-5v6h-4v5h4v-4h5Z" fill-rule="evenodd"/>'
    '<path fill="#fff2c0" d="M16 6h5v13h-5Z"/>'
]


def render(days, mobile=False):
    width, height = (646, 734) if mobile else (1200, 392)
    start, stop = days[0][0], days[-1][0]
    counts = [n for _, n in days]
    current, best = streaks(counts)
    active = len(counts) - counts.count(0)
    summary = (f'{start} to {stop}. {sum(counts):,} contributions on {active} days. '
               f'Current streak: {current} days. Longest in this period: {best} days.')
    parts = [f"""<svg id="still" xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
<title id="title">GitHub activity over the last year</title>
<desc id="desc">{summary}</desc>
<defs>
  <linearGradient id="sky" x2="1" y2=".35"><stop stop-color="#100e25"/><stop offset=".62" stop-color="#1b112b"/><stop offset="1" stop-color="#32172f"/></linearGradient>
</defs>
<style>
text{{font-family:ui-monospace,'SFMono-Regular',Consolas,'Liberation Mono',monospace;font-size:17px;fill:#c8bcd9}}
.number{{font-family:Arial,Helvetica,sans-serif;font-size:42px;font-weight:700;letter-spacing:-1px;fill:#fff5e8}}
.label{{font-family:Arial,Helvetica,sans-serif;font-size:19px;fill:#ebdfef}}
@keyframes shimmer{{0%,13%,100%{{opacity:0}} 4%{{opacity:.82}}}}
@keyframes flicker{{0%,100%{{transform:scale(1)}} 35%{{transform:scale(.96,1.10)}} 70%{{transform:scale(1.06,.92)}}}}
@keyframes pulse{{50%{{stroke-opacity:.35}}}}
.spark{{opacity:0}}
@media (prefers-reduced-motion:no-preference){{
  .spark{{animation:shimmer 7s ease-out infinite}}
  .fire{{transform-origin:24px 45px;animation:flicker 1.4s steps(3) infinite}}
  .run{{animation:pulse 2.4s ease-in-out infinite}}
}}
#still:target * {{animation:none !important}}
</style>
<rect width="{width}" height="{height}" rx="20" fill="url(#sky)"/>
"""]
    add = parts.append

    dividers = ('M323 28v165M30 211h586M30 414h586M30 610h586' if mobile else
                'M293 33v60M573 33v60M864 33v60M44 121h1112M44 322h1112')
    add(f'<path stroke="#46314d" d="{dividers}"/>')

    def text(x, y, value, style=''):
        add(f'<text x="{x}" y="{y}" {style}>{value}</text>')

    for i, (x, n, label) in enumerate([(59, sum(counts), 'Contributions'), (340, active, 'Active days'),
                                        (617, current, 'Current streak'), (910, best, 'Longest streak')]):
        if mobile:
            x = 45 + i % 2 * 308
        add(f'<g transform="translate(0 {i // 2 * 89 if mobile else 0})">')
        add(f'<g transform="translate({x} 40)">{ICONS[i]}</g>')
        text(x + 69, 64, f'{n:,}', 'class="number"')
        if i >= 2:
            text(x + 76 + 23 * len(str(n)), 63, 'day' if n == 1 else 'days', 'class="label"')
        text(x + 70, 92, label, 'class="label"')

        add('</g>')

    # Weeks start on Sunday. GitHub sometimes includes a partial first week.
    offset = (start.weekday() + 1) % 7
    columns = (len(days) + offset + 6) // 7
    per_row = (columns + 1) // 2 if mobile else columns
    pitch = 20 if mobile else 1048 / columns
    left = 78 if mobile else 106
    top = 258 if mobile else 168
    for row, name in [(1, 'Mon'), (3, 'Wed'), (5, 'Fri')]:
        for block in range(2 if mobile else 1):
            text(left - 57, top + 13 + row * 20 + block * 198, name)
    last_label = -4
    for i, (day, count) in enumerate(days):
        col, row = divmod(i + offset, 7)
        block, local_col = divmod(col, per_row)
        if not local_col:
            last_label = -4
        x = left + round(local_col * pitch)
        y = top + block * 198 + row * 20
        if day.day == 1 and local_col - last_label >= 3 and local_col <= per_row - 2:
            text(x, top + block * 198 - 15, MONTHS[day.month - 1])
            last_label = local_col
        level = sum(count >= threshold for threshold in BINS)
        geometry = f'x="{x}" y="{y}" width="16" height="16" rx="3"'
        highlight = ''
        if count and i >= len(days) - current - int(not counts[-1]):
            highlight = ' class="run" stroke="#ffdda0" stroke-width="2"'
        add(f'<rect {geometry} fill="{COLORS[level]}"{highlight}><title>{day} · {count}</title></rect>')
        delay = col * .089 + row * .035
        color = '#fff3b0' if count else '#c792ff22'
        add(f'<rect {geometry} fill="{color}" class="spark" style="animation-delay:{delay:.2f}s"/>')

    def stamp(d):
        return f'{d.day} {MONTHS[d.month-1]} {d.year}'

    if mobile:
        text(323, 650, f'{stamp(start)} – {stamp(stop)}', 'text-anchor="middle"')
    else:
        text(45, 362, f'{stamp(start)} – {stamp(stop)}')
    for i, label in enumerate(['0', '1', '2–3', '4–7', '8+']):
        x = 741 + i * 87 if not mobile else 60 + i * 118
        y = height - 44
        add(f'<rect x="{x}" y="{y}" width="16" height="16" rx="3" fill="{COLORS[i]}"/>')
        text(x + 25, y + 14, label)
    add('</svg>')
    return '\n'.join(parts) + '\n'


if __name__ == '__main__':
    assets = Path(__file__).resolve().parents[1] / 'assets'
    days = calendar()
    (assets / 'activity.svg').write_text(render(days), encoding='utf-8')
    (assets / 'activity-mobile.svg').write_text(render(days, mobile=True), encoding='utf-8')
