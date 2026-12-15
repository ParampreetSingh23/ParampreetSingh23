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
COLORS = ('#282828', '#666666', '#999999', '#c6c6c6', '#ffffff')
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
    '<path fill="#f9f9f9" d="M0 18h12V9h6V3h12v6h6v9h12v6H36v9h-6v6H18v-6h-6v-9H0Z"/>'
    '<path fill="#111111" d="M18 9h12v24H18Z"/>',
    '<path fill="#dedede" d="M0 6h9V0h6v6h18V0h6v6h9v36H0Z"/>'
    '<path fill="#0e0e0e" d="M5 16h38v21H5Z"/>'
    '<path fill="#f7f7f7" d="M11 21h6v5h-6zm10 0h6v5h-6zm10 0h6v5h-6zM11 29h6v5h-6zm10 0h6v5h-6z"/>',
    '<g class="fire"><path fill="#a7a7a7" d="M5 34V18h5v5h5V12h5V0h6v5h5v7h5v10h4v-6h4v19h-5v6h-6v4H15v-4h-5v-7Z"/>'
    '<path fill="#111111" d="M14 39V28h5v-6h5v-7h4v10h5v5h3v9h-5v6H19v-6Z"/>'
    '<path fill="#ffffff" d="M21 45V34h4v-5h3v7h3v9Z"/></g>',
    '<path fill="#e7e7e7" d="M10 1h28v5h10v16h-6v5h-9v5h-6v7h10v5H11v-5h10v-7h-6v-5H6v-5H0V6h10ZM5 11v7h5v4h4v-5h-4v-6Zm38 0h-5v6h-4v5h4v-4h5Z" fill-rule="evenodd"/>'
    '<path fill="#7c7c7c" d="M16 6h5v13h-5Z"/>'
]


# These outlines keep Outfit and DM Sans consistent in standalone SVG images.
# See FONT-LICENSE.txt for credits and the SIL Open Font License.
LETTERS = json.loads(Path(__file__).with_name('lettering.json').read_text())


def lettering(x, y, value, size=18, fill='#cccccc', bold=False, center=False):
    font = LETTERS['outfit' if bold else 'dm-sans']
    scale = size / 1000
    cursor, glyphs = 0, []
    for char in str(value):
        advance, path = font[char]
        if path:
            glyphs.append(f'<path transform="translate({cursor})" d="{path}"/>')
        cursor += advance
    if center:
        x -= cursor * scale / 2
    return (f'<g transform="translate({x:.2f} {y}) scale({scale})" fill="{fill}">'
            + ''.join(glyphs) + '</g>')


def route(food):
    """Shortest forward-only route visiting every occupied day without self-crossing.

    Each week can be traversed vertically once. Carry the cheapest entry path
    for each possible exit row into the next week.
    """
    if not food:
        return []
    first = max(0, min(food)[0] - 4)
    paths = {row: [] for row in range(7)}
    for col in range(first, max(food)[0] + 1):
        rows = [r for r in range(7) if (col, r) in food]
        next_paths = {}
        for entry, prev in paths.items():
            for end in range(7):
                step = 1 if entry <= end else -1
                span = range(entry, end + step, step)
                if all(row in span for row in rows):
                    candidate = prev + [(col, r) for r in span]
                    if end not in next_paths or len(candidate) < len(next_paths[end]):
                        next_paths[end] = candidate
        paths = next_paths
    return min(paths.values(), key=len)


def snake(board, mobile):
    """One timeline drives the head, delayed segments, bites and score."""
    food = {key for key, (_x, _y, n) in board.items() if n}
    if not food:
        return ''
    # Split the path at the mobile calendar break instead of jumping across the image.
    track = route(food)
    segments = []
    for cell in track:
        if not segments or board[cell][0] < board[segments[-1][-1]][0]:
            segments.append([])
        segments[-1].append(cell)
    tick = .115
    length = 11
    run = sum(len(part) + length + 2 for part in segments)
    duration = (run + 32) * tick
    frames, effects, sprites, bites = [], [], [], []
    style = ['.game{display:none}', '@media (prefers-reduced-motion:no-preference){',
             '.game{display:inline}', '.food{transform-box:fill-box;transform-origin:center}',
             f'.play{{animation-duration:{duration:.3f}s;animation-timing-function:linear;'
             'animation-iteration-count:infinite}']
    colors = ['#ffffff', '#f5f5f5', '#ebebeb', '#e1e1e1', '#d7d7d7',
              '#cdcdcd', '#c3c3c3', '#b9b9b9', '#afafaf', '#a5a5a5', '#9b9b9b']

    def at(t):
        return f'{100*t/(run+32):.3f}%'

    def animation(name, rules):
        frames.append('@keyframes ' + name + '{' + ''.join(rules) + '}')

    # Start with a short tail. Reveal extra segments as the score rises.
    thresholds = {j: 1 + (j-5)*len(food)//7 for j in range(5, length)}
    start = 1
    for index, part in enumerate(segments):
        moves, headings = [], []
        angle = None
        for k, pos in enumerate(part):
            x, y, count = board[pos]
            time = start + k
            if count:
                bites.append((time, pos))
            if k + 1 < len(part):
                dy = part[k+1][1] - pos[1]
                if angle != dy:
                    headings.append(f'{at(time)}{{transform:rotate({90*dy}deg)}}')
                    angle = dy
            # Only turns need keyframes since all straight runs are at constant speed.
            if k == 0 or k == len(part)-1 or part[k+1][1]-pos[1] != pos[1]-part[k-1][1]:
                moves.append(f'{at(time)}{{transform:translate({x+8}px,{y+8}px)}}')
        headings.insert(0,'0%{transform:rotate(0deg)}')
        headings.append('100%{transform:rotate(0deg)}')
        animation(f'face{index}', headings)
        # Hold a segment at its endpoint while it fades so the tail disappears in order.
        last = start + len(part) - 1
        x0, y0, _ = board[part[0]]
        x1, y1, _ = board[part[-1]]
        moves.insert(0, f'0%,{at(start-.5)}{{opacity:0;transform:translate({x0+8}px,{y0+8}px)}}')
        moves.append(f'{at(start)},{at(last)}{{opacity:1}}')
        moves.append(f'{at(last+.75)},100%{{opacity:0;transform:translate({x1+8}px,{y1+8}px)}}')
        animation(f'walk{index}', moves)
        for j in reversed(range(length)):
            size = 18 if j < 4 else 22 - j
            delay = j * tick
            sprites.append(f'<g class="play" style="animation-name:walk{index};animation-delay:{delay:.3f}s" opacity="0">')
            if j:
                growth = f' class="play" style="animation-name:grow{j}"' if j in thresholds else ''
                sprites.append(f'<g{growth}><rect x="{-size/2}" y="{-size/2}" width="{size}" height="{size}" '
                               f'rx="6" stroke="#080808" stroke-width="1" fill="{colors[j]}"/>'
                               '<path fill="#1a1a1a" d="M0-3 3 0 0 3-3 0Z"/></g>')
            else:
                sprites.append(f'<g class="play" style="animation-name:face{index};animation-timing-function:steps(1)">'
                               '<path fill="none" stroke="#ffffff" stroke-width="2" stroke-linecap="round" '
                               'd="M9 0h5l3-2m-3 2 3 2"/>'
                               '<rect x="-11" y="-11" width="23" height="22" rx="7" fill="#ffffff" stroke="#000000" stroke-width="2"/>'
                               '<rect x="-7" y="-9" width="10" height="2" rx="1" fill="#cccccc"/>'
                               '<path fill="#000000" d="M3-8h5v5H3zM3 3h5v5H3z"/>'
                               '<path fill="white" d="M6-7h2v2H6zM6 4h2v2H6z"/></g>')
            sprites.append('</g>')
        start += len(part) + length + 2

    for segment, threshold in thresholds.items():
        when = bites[threshold - 1][0]
        animation(f'grow{segment}', [f'0%,{at(when)}{{opacity:0}}',
                                      f'{at(when+.65)},100%{{opacity:1}}'])

    # The grid fills back in from left to right before the next round.
    for i, (time, pos) in enumerate(bites):
        x, y, _ = board[pos]
        appear = run + 10 * i / len(bites)
        animation(f'bite{i}', [
            f'0%,{at(time-.025)}{{opacity:1;transform:scale(1)}}',
            f'{at(time+.025)},{at(appear)}{{opacity:0;transform:scale(.2)}}',
            f'{at(appear+3)},100%{{opacity:1;transform:scale(1)}}'])
        style.append(f'#d{pos[0]}-{pos[1]}{{animation-name:bite{i}}}')
        animation(f'pop{i}', [
            f'0%,{at(time-.1)}{{opacity:0;transform:scale(.5)}}',
            f'{at(time+.6)}{{opacity:1;transform:scale(1)}}',
            f'{at(time+2.6)},100%{{opacity:0;transform:scale(1.5)}}'])
        effects.append(f'<g transform="translate({x+8} {y+8})"><path class="play" opacity="0" '
                       f'style="animation-name:pop{i}" fill="#ffffff" '
                       'd="M-13-12h4v4h-4zM9 8h4v4H9zM-12 9h3v3h-3zM9-12h3v3H9z"/></g>')

    # An apple and a running score count active days, regardless of contribution count.
    x, y = (497, 647) if mobile else (574, 356)
    score = [f'<g transform="translate({x} {y})">',
             '<path fill="#eeeeee" d="M-76-6h5v-4h7v2h5v-2h7v4h4V5h-3v5h-4v3h-6v-2h-4v2h-6v-3h-3V5h-2Z"/>'
             '<path fill="#b3b3b3" d="M-62-12v-5h4v-3h7v5h-4v3Z"/>'
             '<path fill="#777777" d="M-72-4h3v5h-3Z"/>',
             lettering(3, 7, '/ '+str(len(food)), 20)]
    # Reuse digit outlines instead of duplicating the glyph paths for every score.
    defs = ''.join(f'<g id="digit{n}">{lettering(0,0,n,23,"#ffffff",True,True)}</g>' for n in range(10))
    score.append(f'<defs>{defs}</defs>')
    for i, time in enumerate([0]+[t for t, _ in bites]):
        end = bites[i][0] if i < len(bites) else run + 9
        reset = '0%,100%{opacity:0}' if i else at(run + 9) + ',100%{opacity:1}'
        animation(f'score{i}', [reset, f'{at(time)}{{opacity:1}}{at(end)}{{opacity:0}}'])
        score.append(f'<g class="play" opacity="0" style="animation-name:score{i};animation-timing-function:steps(1)">')
        for j, digit in enumerate(reversed(str(i))):
            score.append(f'<use href="#digit{digit}" x="{-13-15*j}" y="7"/>')
        score.append('</g>')
    score.append('</g>')
    style.extend(['}', '#still:target .game{display:none}'])
    return ('<style>\n' + '\n'.join(frames + style) + '\n</style>\n<g class="game">\n'
            + '\n'.join(effects + sprites + score) + '\n</g>')


def render(days, mobile=False):
    width, height = (646, 734) if mobile else (1200, 392)
    start, stop = days[0][0], days[-1][0]
    counts = [n for _, n in days]
    current, best = streaks(counts)
    active = len(counts) - counts.count(0)
    summary = (f'{start} to {stop}. {sum(counts):,} contributions on {active} days. '
               f'Current streak: {current} days. Longest in this period: {best} days.')
    parts = [f"""<svg id="still" xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
<title id="title">Contribution snake · GitHub activity over the last year</title>
<desc id="desc">{summary} The snake scores one point per active day.</desc>
<defs>
  <linearGradient id="sky" x2="1" y2=".35"><stop stop-color="#080808"/><stop offset=".62" stop-color="#0e0e0e"/><stop offset="1" stop-color="#161616"/></linearGradient>
  <pattern id="tone" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(25)">
    <circle cx="2" cy="2" r="1.2" fill="#fff" opacity=".15"/>
  </pattern>
</defs>
<style>
@keyframes flicker{{0%,100%{{transform:scale(1)}} 35%{{transform:scale(.96,1.10)}} 70%{{transform:scale(1.06,.92)}}}}
@media (prefers-reduced-motion:no-preference){{
  .fire{{transform-origin:24px 45px;animation:flicker 1.4s steps(3) infinite}}
}}
#still:target * {{animation:none !important}}
</style>
<rect width="{width}" height="{height}" rx="6" fill="url(#sky)"/>
<path d="M{width-174} 0H{width}V114Z M0 {height-64}v64h142Z" fill="url(#tone)"/>
<rect x="2" y="2" width="{width-4}" height="{height-4}" rx="4" fill="none" stroke="#777" stroke-width="2"/>
"""]
    add = parts.append

    dividers = ('M323 28v165M30 211h586M30 414h586M30 610h586' if mobile else
                'M293 33v60M573 33v60M864 33v60M44 121h1112M44 322h1112')
    add(f'<path stroke="#4d4d4d" d="{dividers}"/>')

    def text(x, y, value, style=''):
        if style == 'number':
            add(lettering(x, y, value, 44, '#ffffff', bold=True))
        elif style == 'label':
            add(lettering(x, y, value, 20, '#dedede'))
        else:
            add(lettering(x, y, value, 19))

    for i, (x, n, label) in enumerate([(59, sum(counts), 'Contributions'), (340, active, 'Active days'),
                                        (617, current, 'Current streak'), (910, best, 'Longest streak')]):
        if mobile:
            x = 45 + i % 2 * 308
        add(f'<g transform="translate(0 {i // 2 * 89 if mobile else 0})">')
        add(f'<g transform="translate({x} 40)">{ICONS[i]}</g>')
        text(x + 69, 64, f'{n:,}', 'number')
        if i >= 2:
            text(x + 78 + sum(LETTERS["outfit"][d][0] for d in str(n)) * .044, 63, 'day' if n == 1 else 'days', 'label')
        text(x + 70, 92, label, 'label')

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
    board = {}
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
        board[col, row] = (x, y, count)
        if count:
            add(f'<rect {geometry} fill="{COLORS[0]}"/>')
        attrs = f' id="d{col}-{row}" class="play food"' if count else ''
        if count and i >= len(days) - current - int(not counts[-1]):
            attrs += ' stroke="#ffffff" stroke-width="2" stroke-dasharray="4 2"'
        add(f'<rect {geometry} fill="{COLORS[level]}"{attrs}><title>{day} · {count}</title></rect>')

    def stamp(d):
        return f'{d.day} {MONTHS[d.month-1]} {d.year}'

    text(45, 653 if mobile else 362, f'{stamp(start)} – {stamp(stop)}')
    for i, label in enumerate(['0', '1', '2–3', '4–7', '8+']):
        x = 741 + i * 87 if not mobile else 60 + i * 118
        y = height - 44
        add(f'<rect x="{x}" y="{y}" width="16" height="16" rx="3" fill="{COLORS[i]}"/>')
        text(x + 25, y + 14, label)
    # Complete partial weeks with invisible, unscored squares. The snake
    # can turn through these positions without inventing any dated cells.
    for col in (0, columns - 1):
        block, local_col = divmod(col, per_row)
        x = left + round(local_col * pitch)
        for row in range(7):
            board.setdefault((col, row), (x, top + block * 198 + row * 20, 0))
    add(snake(board, mobile))
    add('</svg>')
    return '\n'.join(parts) + '\n'


if __name__ == '__main__':
    assets = Path(__file__).resolve().parents[1] / 'assets' / 'manga'
    days = calendar()
    (assets / 'activity.svg').write_text(render(days), encoding='utf-8')
    (assets / 'activity-mobile.svg').write_text(render(days, mobile=True), encoding='utf-8')
