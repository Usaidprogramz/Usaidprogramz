"""Render the public GitHub calendar as a self-contained profile graphic."""
from datetime import date, timedelta
from pathlib import Path
from urllib.request import Request, urlopen
import re

request = Request('https://github.com/users/Usaidprogramz/contributions',
                  headers={'Accept-Language': 'en-US', 'User-Agent': 'Usaidprogramz-profile'})
with urlopen(request, timeout=30) as response:
    page = response.read().decode()
cells = re.findall(r'data-date="([\d-]+)" id="([^"]+)" data-level="(\d)"', page)
tips = dict(re.findall(r'for="(contribution-day-component-[^"]+)"[^>]*>(No|[\d,]+) contributions? on', page))
data = {}
for day, key, level in cells:
    count = int(tips[key].replace(',', '').replace('No', '0'))
    data[date.fromisoformat(day)] = count
first, last = min(data), max(data)
if not 360 <= len(data) <= 373 or len(data) != (last-first).days+1:
    raise ValueError('Incomplete calendar')
total = sum(data.values())
if total != int(re.search(r'([\d,]+)\s+contributions?\s+in the last year', page)[1].replace(',', '')):
    raise ValueError('Calendar total mismatch')
longest = streak = 0
for day in sorted(data):
    streak = streak + 1 if data[day] else 0
    longest = max(streak, longest)
metrics = [(total,'Contributions'), (sum(bool(v) for v in data.values()),'Active days'),
           (longest,'Longest streak (days)'), (max(data.values()),'Most in one day')]
print(first,last,metrics)
svg = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="435" viewBox="0 0 1200 435">
<style>text{font-family:DejaVu Sans,Arial,sans-serif;fill:#c1d4e0}.num{font-weight:700;fill:#78f6ee;font-size:48px}
</style>
<rect width="1200" height="435" fill="#09131d" rx="22"/>''']
def label(x,y,value,size=18,extra=''):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" {extra}>{value}</text>')
for i,(value,name) in enumerate(metrics):
    x=42+i*293
    label(x,72,value,48,'class="num"')
    label(x,105,name,20)
    if i:
        svg.append(f'<path d="M{x-28} 38v70" stroke="#274054"/>')
svg.append('<path d="M42 134h1116" stroke="#274054"/>')
palette=['#1b3040','#245c70','#218f9a','#36c9bc','#90fff0']
start = first-timedelta(days=(first.weekday()+1)%7)
for i,name in [(1,'Mon'),(3,'Wed'),(5,'Fri')]:
    label(41,210+i*21,name,16)
# Traverse active rows in each week, entering from the nearer end.
route = [(0, 3)]
for col in range((last-start).days//7+1):
    rows = [r for r in range(7) if data.get(start+timedelta(days=7*col+r))]
    if col:
        route.append((col, route[-1][1]))
    if rows:
        if abs(route[-1][1]-rows[-1]) < abs(route[-1][1]-rows[0]):
            rows.reverse()
        for target in (rows[0],rows[-1]):
            while route[-1][1] != target:
                route.append((col,route[-1][1]+(1 if target>route[-1][1] else -1)))
steps = len(route)+22
frames = ''.join(f'{100*i/steps:.3f}%{{transform:translate({104+20*x}px,{204+21*y}px)}}' for i,(x,y) in enumerate(route))
svg.append('<style>.snake{display:none}@media(prefers-reduced-motion:no-preference){'
           '.snake{display:block;animation:travel '+str(steps*120)+'ms linear infinite both}'
           '@keyframes travel{'+frames+'100%{transform:translate('+str(104+20*route[-1][0])+'px,'+str(204+21*route[-1][1])+'px)}}'
           '.meal{animation:eat '+str(steps*120)+'ms linear infinite}'
           '@keyframes eat{0%,99%,100%{opacity:1}1%,12%{opacity:.12}22%{opacity:1}}}</style>')
for day,count in sorted(data.items()):
    week,row=divmod((day-start).days,7)
    x,y=96+week*20,196+row*21
    if day.day==1 and week<52:
        label(x,178,day.strftime('%b'),17)
    color=palette[sum(count>=v for v in (1,3,6,10))]
    effect = ''
    if count:
        visit = route.index((week,row))
        effect = f'class="meal" style="animation-delay:{visit*120}ms"'
    svg.append(f'<rect x="{x}" y="{y}" width="16" height="17" rx="4" fill="{color}" {effect}/>')
# A tapered violet tail and a bright head. Fade at both ends of the loop.
end = 100*(len(route)-1)/steps
svg.append(f'<style>@media(prefers-reduced-motion:no-preference){{.snake{{animation-name:travel,show}}@keyframes show{{0%,{end:.2f}%,100%{{opacity:0}}2%,{end-2:.2f}%{{opacity:1}}}}}}</style>')
for i in reversed(range(9)):
    radius = 9-i*.65
    color = ['#fcffed','#b7fffa','#75fff1','#5be6ff','#64c6ff','#859aff','#9584ff','#ac75fc','#bf81ff'][i]
    svg.append(f'<g class="snake" style="animation-delay:{i*120}ms"><rect x="{-radius}" y="{-radius}" width="{2*radius}" height="{2*radius}" rx="5" fill="{color}" stroke="#09131d" stroke-width="1.5"/>')
    if not i:
        svg.append('<circle cx="3" cy="-3" r="1.8" fill="#09131d"/><circle cx="3" cy="3" r="1.8" fill="#09131d"/>')
    svg.append('</g>')
label(42,395,f'{first:%d %b %Y} – {last:%d %b %Y}',19)
for i,name in enumerate(['0','1–2','3–5','6–9','10+']):
    x=738+i*85
    svg.append(f'<rect x="{x}" y="381" width="16" height="16" rx="4" fill="{palette[i]}"/>')
    label(x+23,395,name,16)
svg.append('</svg>')
Path('assets/activity.svg').write_text('\n'.join(svg)+'\n')
