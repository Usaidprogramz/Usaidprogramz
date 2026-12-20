"""Aggregate GitHub Linguist byte counts for original public repositories."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape
import json
import os

def get(path):
    headers = {'User-Agent': 'Usaidprogramz-profile'}
    if os.getenv('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    with urlopen(Request('https://api.github.com/' + path, headers=headers), timeout=30) as response:
        return json.load(response)

def counts():
    repos = []
    page = 1
    while True:
        batch = get(f'users/Usaidprogramz/repos?per_page=100&page={page}')
        repos.extend(r['name'] for r in batch if not r['fork'] and not r['private'])
        if len(batch) < 100:
            break
        page += 1
    result = Counter()
    with ThreadPoolExecutor(3) as pool:
        for sizes in pool.map(get, ['repos/Usaidprogramz/'+name+'/languages' for name in sorted(repos)]):
            result.update(sizes)
    if not sum(result.values()):
        raise ValueError('Missing language data')
    return result

def render(data):
    colors = ['#72f6ef','#899aff','#f8b96a','#d897ff','#69baff','#ff829c']
    items = data.most_common()
    if len(items)>6:
        items = items[:5]+[('Other',sum(v for _,v in items[5:]))]
    total = sum(data.values())
    parts = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="296" viewBox="0 0 1200 296">
<style>text{font-family:DejaVu Sans,Arial,sans-serif;fill:#d3e1e9;font-size:23px}
@media(prefers-reduced-motion:no-preference){#bar{animation:grow 1.2s ease-out}@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}}</style>
<rect width="1200" height="296" fill="#09131d" rx="22"/>
<text x="42" y="58" style="font-size:29px;font-weight:bold;fill:#f6fbff">Most used languages</text>
<text x="1158" y="56" text-anchor="end" style="font-size:19px;fill:#adc4d3">Public repositories · By bytes · Forks excluded</text>
<defs><clipPath id="track"><rect x="42" y="90" width="1116" height="22" rx="11"/></clipPath></defs>
<g clip-path="url(#track)"><g id="bar">''']
    offset = 42
    labels = []
    for i,(name,value) in enumerate(items):
        size = 1116*value/total
        parts.append(f'<rect x="{offset:.3f}" y="90" width="{size:.3f}" height="22" fill="{colors[i]}"/>')
        offset += size
        x,y=52+385*(i%3),179+65*(i//3)
        labels.append(f'<circle cx="{x}" cy="{y-8}" r="8" fill="{colors[i]}"/><text x="{x+22}" y="{y}">{escape(name)}</text><text x="{x+330}" y="{y}" text-anchor="end" style="fill:{colors[i]};font-weight:bold">{value/total:.1%}</text>')
    return '\n'.join(parts+['</g></g>']+labels+['</svg>'])

if __name__ == '__main__':
    from pathlib import Path
    Path('assets/languages.svg').write_text(render(counts())+'\n')
