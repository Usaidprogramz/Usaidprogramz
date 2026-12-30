"""Refresh only the project directory in the profile README."""
from pathlib import Path
from urllib.parse import quote
import base64
from urllib.error import HTTPError
import html
import re
from languages import get

OWNER = 'Usaidprogramz'
START = '<!-- projects:start -->'
END = '<!-- projects:end -->'
# Keep the hand-written case studies and portfolio link outside the directory.
FEATURED = {1441079279, 1185139546, 1343081271}
DATA_SCIENCE = 1333384371
COLLECTIONS = {
    DATA_SCIENCE: {'NumPy Linear Regression project'},
    1355808866: {'DecodeLabs_Project2_Fraud_Detection',
                 'DecodeLabs_Project_1_Advanced_EDA_Feature_Engineering',
                 'DecodeLabs_Project_3_Customer_Segmentation'},
    820869530: set(),
}
LABELS = {
    'Car Praking': ('Parking Manager', 'C++ parking records and fee calculations for cars, bikes and buses.'),
    'OOPS_PROJECT': ('Management Suite', 'C++ console tools for student grades, bank accounts and library loans.'),
}
OVERVIEWS = {
    "Bike Share Rebalancing": "Distributed 16 bikes by demand, serving 267 more requests than an even split over 90 simulated mornings.",
    "Checkout Experiment Audit": "Showed how early stopping raised false wins from 5% to 19% in 100,000 simulated A/B tests.",
    "Depot Charging Peaks": "Detected 64 of 67 simulated EV charging peaks with a calibrated half-hour alert.",
    "Digit Review Classifier": "Caught 7 of 10 classification errors by reviewing the 45 least confident digit predictions.",
    "Motor Fault Validation": "Measured a drop in balanced accuracy from 98.7% to 66.3% on previously unseen simulated motors.",
    "Network Downtime Audit": "Merged overlapping outages in SQL and reported monitoring coverage separately from uptime.",
    "Penguin Mass Estimates": "Reduced mean absolute error from 326 g to 297 g by adding species to a flipper-length model.",
    "Phone Repair Wait Times": "Used Kaplan–Meier estimates to include open tickets when predicting seven-day repair completion.",
    "Retail Demand Forecasting": "Compared last week’s orders with a four-week average before and after a simulated demand surge."
}
SUPPORT = re.compile(r'(?:[.].*|assets?|docs?|documentation|src|source|scripts?|notebooks?|examples?|tests?|images?|data|datasets?|shared|common|utils?|build|dist|node_modules|vendor|__pycache__|venv|models?|reports?|results?|outputs?|config|lib|include|public|resources?|templates?)', re.I)

def clean(value):
    text = ' '.join(value.split())
    text = text[:137].rstrip() + '…' if len(text) > 140 else text
    return re.sub(r'([\\|`*_\[\]~])', r'\\\1', html.escape(text, quote=False))

def overview(fetch, name, folder):
    if folder in OVERVIEWS:
        return OVERVIEWS[folder]
    # For new projects use the opening prose, skipping headings and metadata.
    try:
        file = fetch(f'repos/{OWNER}/{name}/contents/{quote(folder, safe="")}/README.md')
    except HTTPError as exc:
        if exc.code != 404:
            raise
        return f'Explore the {folder} analysis.'
    body = base64.b64decode(file.get('content', '')).decode('utf-8', errors='replace')
    body = re.sub(r'<!--.*?-->|^\x60{3}.*?^\x60{3}', '', body, flags=re.S | re.M)
    for paragraph in re.split(r'\n\s*\n', body):
        lines = [line.strip() for line in paragraph.splitlines()
                 if not line.lstrip().startswith(('#', '!', '|', '<', '---'))]
        prose = re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', ' '.join(lines)).strip()
        if prose and prose != folder:
            return prose
    return f'Explore the {folder} analysis.'

def directory(fetch=get):
    repos = {}
    page = 1
    while True:
        batch = fetch(f'users/{OWNER}/repos?per_page=100&page={page}')
        if not isinstance(batch, list):
            raise ValueError('Invalid repository listing')
        for r in batch:
            if (r['owner']['login'].lower() == OWNER.lower() and not r['private']
                    and not r['fork'] and r['id'] not in FEATURED
                    and r['name'].lower() != OWNER.lower()
                    and 'portfolio-hide' not in r.get('topics', [])):
                repos[r['id']] = r
        if len(batch) < 100:
            break
        page += 1
    rows, folders, classic = [], [], []
    for rid, r in sorted(repos.items(), key=lambda pair: pair[1]['created_at'], reverse=True):
        name = quote(r['name'], safe='')
        url = f'https://github.com/{OWNER}/{name}'
        if rid not in COLLECTIONS:
            desc = r.get('description') or r.get('language') or 'View project files on GitHub.'
            rows.append((r['name'], url, desc))
            continue
        root = fetch(f'repos/{OWNER}/{name}/contents')
        if not isinstance(root, list) or len(root) >= 1000:
            raise ValueError('Incomplete directory listing')
        for item in sorted(root, key=lambda f: f['name'].lower()):
            folder = item['name']
            if item['type'] != 'dir' or SUPPORT.fullmatch(folder) or folder in COLLECTIONS[rid]:
                continue
            link = url + '/tree/' + quote(r['default_branch']) + '/' + quote(folder, safe='')
            if rid == 820869530 and folder in LABELS:
                title, desc = LABELS[folder]
                classic.append((title, link, desc))
            elif rid == DATA_SCIENCE:
                folders.append((folder, link, overview(fetch, name, folder)))
            else:
                folders.append((folder, link, 'Part of ' + r['name'].replace('-', ' ').replace('_', ' ')))
    projects = rows + folders + classic
    if not projects:
        return ''
    lines = ['## Project directory', '', '| Project | Overview |', '| --- | --- |']
    for title, url, desc in projects:
        lines.append(f'| [{clean(title)}]({url}) | {clean(desc)} |')
    return '\n'.join(lines)

def update(source, block):
    if source.count(START) != 1 or source.count(END) != 1 or source.index(START) > source.index(END):
        raise ValueError('Missing or ambiguous project markers')
    return source.split(START)[0] + START + '\n\n' + block + '\n\n' + END + source.split(END)[1]

if __name__ == '__main__':
    path = Path('README.md')
    path.write_text(update(path.read_text(), directory()))
