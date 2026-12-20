"""Publish new public projects to the explicitly activated LinkedIn member only."""
import base64
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, build_opener, HTTPRedirectHandler
from languages import get
from projects import OWNER, COLLECTIONS, FEATURED, SUPPORT

STATE = Path('.github/linkedin-state.json')

CODE = re.compile(r'\.(py|ipynb|js|jsx|ts|tsx|cpp|java|sql|php|go|rs|r|html|cs|swift|kt|dart)$', re.I)

def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()

def report(message):
    print(message)
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as out:
            out.write(message+'\n\n')

def save(state):
    STATE.write_text(json.dumps(state,sort_keys=True,indent=2)+'\n')
    def git(*args):
        subprocess.run(['git',*args],check=True)
    git('add',str(STATE))
    git('-c','user.name=github-actions[bot]','-c','user.email=41898282+github-actions[bot]@users.noreply.github.com','commit','-m','Record LinkedIn project sync state','--',str(STATE))
    git('push','origin','HEAD:main')

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def linkedin(payload=None):
    token=os.environ.get('LINKEDIN_ACCESS_TOKEN')
    if not token:
        raise RuntimeError('Missing LINKEDIN_ACCESS_TOKEN in Actions secrets')
    url='https://api.linkedin.com/v2/'+('ugcPosts' if payload else 'userinfo')
    headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'}
    if payload:
        headers['X-Restli-Protocol-Version']='2.0.0'
    req=Request(url,data=json.dumps(payload).encode() if payload else None,headers=headers)
    with build_opener(NoRedirect).open(req,timeout=30) as response:
        if not payload:
            return json.load(response)
        if response.status != 201:
            raise RuntimeError('Unconfirmed LinkedIn response. Inspect manually.')
        return response.headers.get('X-RestLi-Id','')

def member():
    info=linkedin()
    name=' '.join(info.get('name','').split())
    if name.casefold()!='muhammad usaid' or not re.fullmatch(r'[\w-]+',info.get('sub','')):
        raise RuntimeError('Unexpected LinkedIn member. Check the authorized account.')
    report('LinkedIn identity check passed for Muhammad Usaid. Confirm the profile URL in LinkedIn before activation.')
    return info['sub']

def inventory():
    page=1
    result={}
    while True:
        batch=get(f'users/{OWNER}/repos?per_page=100&page={page}')
        if not isinstance(batch,list):
            raise ValueError('Incomplete GitHub inventory')
        for r in batch:
            rid=r['id']
            if r['owner']['login']!=OWNER or r['private'] or r['fork'] or rid in FEATURED or rid==874333898:
                continue
            root='repos/'+OWNER+'/'+quote(r['name'],safe='')
            folders=['']
            if rid in COLLECTIONS:
                listing=get(root+'/contents')
                if len(listing)>=1000:
                    raise ValueError('Incomplete directory')
                folders=[f['name'] for f in listing if f['type']=='dir' and not SUPPORT.fullmatch(f['name']) and f['name'] not in COLLECTIONS[rid] and not (rid==820869530 and f['name'] in ('OOPS_PROJECT','Car Praking'))]
            for folder in folders:
                url='https://github.com/'+OWNER+'/'+r['name']
                if folder:
                    url+='/tree/'+quote(r['default_branch'])+'/'+quote(folder,safe='')
                result[digest(str(rid)+'/'+folder.casefold())]=(r,folder,url,root)
        if len(batch)<100:
            return result
        page+=1

def hidden(r):
    return r['fork'] or r['private'] or r['archived'] or r['owner']['login']!=OWNER or bool({'portfolio-hide','linkedin-hide'} & set(r.get('topics',[])))

def safe(text):
    text=' '.join(text.split())
    if not 15<=len(text)<=300 or re.search(r'https?://|@|[<>]|(?:token|password|secret|api.key)\s*[:=]|[A-Za-z0-9_-]{45}',text,re.I):
        return ''
    return text.rstrip('.')+'.'

def draft(item):
    r,folder,url,root=item
    fresh=get(root)
    if hidden(fresh) or fresh['id']!=r['id'] or fresh['full_name']!=OWNER+'/'+r['name'] or not fresh['size']:
        return
    head=get(root+'/commits/'+quote(r['default_branch'],safe=''))['sha']
    tree=get(root+'/git/trees/'+head+'?recursive=1')
    if tree['truncated']:
        return
    prefix=folder+'/' if folder else ''
    files=[f for f in tree['tree'] if f['type']=='blob' and f['path'].startswith(prefix) and not re.search(r'(^|/)(vendor|dist|node_modules|build|venv|\.venv|third_party)/',f['path'])]
    readme=next((f for f in files if f['path'].lower()==prefix.lower()+'readme.md'),None)
    sources=[f for f in files if CODE.search(f['path']) and 500<=f['size']<=900000 and '.min.' not in f['path']]
    if not readme or readme['size']>120000 or not sources:
        return
    def read(f):
        return base64.b64decode(get(root+'/git/blobs/'+f['sha'])['content']).decode('utf8','replace')
    doc=read(readme)
    purpose=safe(fresh.get('description') or '') if not folder else ''
    if not purpose:
        purpose=next((safe(line) for line in doc.splitlines() if re.match(r'^[A-Za-z]',line) and safe(line)), '')
    title=folder or r['name']
    if not purpose or not re.fullmatch(r'[\w .+-]{1,80}',title):
        return
    source=max(sources,key=lambda f:f['size'])
    code=read(source)
    ext=source['path'].rsplit('.',1)[1].lower()
    if ext=='ipynb':
        code='\n'.join(''.join(cell['source']) for cell in json.loads(code)['cells'] if cell['cell_type']=='code')
    if len(code.strip())<300 or len(code.splitlines())<8:
        return
    lang={'py':'Python','ipynb':'Jupyter Notebook','js':'JavaScript','ts':'TypeScript','sql':'SQL','cpp':'C++'}.get(ext,ext.upper())
    detail=f'I used {lang} for the implementation.'
    for pattern,fact in [(r'\btrain_test_split\(', 'I used a train/test split to separate training examples from evaluation data.'),(r'\bpd\.read_csv\(', 'I used pandas to load CSV data into a DataFrame.'),(r'\bGridSearchCV\(', 'I used GridSearchCV to compare model settings with cross-validation.')]:
        if re.search(pattern,code):
            detail=fact
            break
    tag={'py':'#Python','ipynb':'#DataScience','sql':'#SQL','js':'#JavaScript','ts':'#TypeScript'}.get(ext,'#SoftwareDevelopment')
    question = 'Which edge case would you test first, and what would you expect the project to do?'
    if 'train/test' in detail:
        question = 'How would you split the data if the next batch came from a different time period?'
    elif 'CSV data' in detail:
        question = 'Which checks would you run first if the next CSV arrived with missing columns or inconsistent dates?'
    elif 'GridSearchCV' in detail:
        question = 'How would you decide whether a small improvement in validation scores was worth the extra training time?'
    return (f'{purpose}\n\nI’ve shared {title} on GitHub. {detail} The README and source are available together so you can compare the project description with the implementation.\n\n'
            f'I’d especially appreciate feedback from people who have worked on similar problems. {question}\n\n'
            f'{url}\n\n{tag} #BuildInPublic'),digest(code.strip())

def publish(state,key,subject,text,fingerprint):
    payload={'author':'urn:li:person:'+subject,'lifecycleState':'PUBLISHED',
        'specificContent':{'com.linkedin.ugc.ShareContent':{'shareCommentary':{'text':text},'shareMediaCategory':'NONE'}},
        'visibility':{'com.linkedin.ugc.MemberNetworkVisibility':'PUBLIC'}}
    # Persist a reservation before POST. Never retry an uncertain submission.
    state['projects'][key]='reserved'
    state['sources'].append(fingerprint)
    save(state)
    identifier=linkedin(payload)
    state['projects'][key]='published'
    save(state)
    report('LinkedIn accepted the post.' + (' https://www.linkedin.com/feed/update/'+identifier+'/' if re.fullmatch(r'urn:li:(share|ugcPost):[0-9]+',identifier) else ''))

def main():
    mode=os.environ.get('MODE','preview')
    state=json.loads(STATE.read_text()) if STATE.exists() else {'enabled':False,'projects':{},'sources':[]}
    if mode=='pause':
        if state['enabled']:
            state['enabled']=False
            save(state)
        report('Publishing paused.')
        return
    if mode=='scheduled' and not state['enabled']:
        report('Inactive. Run preview and then activate.')
        return
    items=inventory()
    if mode=='preview':
        if os.getenv('LINKEDIN_ACCESS_TOKEN'):
            member()
        else:
            report('No LinkedIn secret configured for this run.')
        if not state['enabled']:
            report('Activation will baseline the current inventory and enable future posts only.')
        report(f'Preview only. {len(items)} non-featured projects in inventory. Nothing posted.')
        return
    if mode=='activate':
        if state['enabled']:
            report('Already active. No changes.')
            return
        identity=digest(member())
        if state.get('member',identity)!=identity:
            raise RuntimeError('Member changed')
        state.update(enabled=True,member=identity)
        for key in items:
            state['projects'].setdefault(key,'baseline')
        save(state)
        report('Activated for future projects only. Nothing posted.')
        return
    if mode!='scheduled':
        raise ValueError('Invalid mode')
    for key,item in items.items():
        if key in state['projects'] or hidden(item[0]):
            continue
        result=draft(item)
        if not result or result[1] in state['sources']:
            continue
        subject=member()
        if digest(subject)!=state['member']:
            raise RuntimeError('LinkedIn identity changed')
        publish(state,key,subject,*result)
        return
    report('No eligible new projects.')

if __name__=='__main__':
    main()
