"""Run from repository root with Python 3.11+. Only public API data."""
from collections import Counter
from datetime import datetime, timezone, timedelta
from html import escape
import os
import json
from pathlib import Path
from urllib.request import Request, urlopen
import re

owner = 'Yola1147'
today = datetime.now(timezone.utc).date()
assets = Path('assets')

def get(path):
    req = Request('https://api.github.com/' + path, headers={'User-Agent':'Yola1147-profile'})
    if token := os.getenv('PROFILE_TOKEN'):
        req.add_header('Authorization', 'Bearer ' + token)
    with urlopen(req, timeout=30) as resp:
        return json.load(resp)

def pages(path):
    for page in range(1, 21):
        data = get(f'{path}?per_page=100&page={page}')
        yield from data
        if len(data) < 100:
            return

repos = [r for r in pages(f'users/{owner}/repos')
         if r['visibility']=='public' and not r['private'] and r['owner']['login']==owner
         and r['name'].lower()!=owner.lower()]
langs = Counter()
for repo in repos:
    langs.update(get('repos/'+repo['full_name']+'/languages'))

days = Counter()
seen = set()
for e in pages(f'users/{owner}/events/public'):
    age = (today - datetime.fromisoformat(e['created_at']).date()).days
    if age >= 30:
        break
    if e['public'] and age >= 0 and e['id'] not in seen:
        days[age] += 1
        seen.add(e['id'])

projects = [(r['full_name'],r['name'],r['language'] or 'GitHub',0)
            for r in repos if 'profile-featured' in r['topics'] and not r['fork']
            and re.fullmatch('[a-zA-Z0-9._-]{1,28}',r['name'])]
if any(r['name']=='BYDLO' and r['fork'] for r in repos):
    projects.append(('Yola1147/BYDLO','BYDLO','Форк  /  Rust  +  Slint',1))
for n,title,i in [(647,'Локализация интерфейса',2),(648,'Notice и Phase в Slint',3),(652,'Единый файл настроек',4)]:
    pr = get(f'repos/endercodezz/BYDLO/pulls/{n}')
    if pr['merged'] and pr['user']['login']==owner:
        projects.append((f'endercodezz/BYDLO/pull/{n}',title,f'BYDLO  /  #{n}  ·  Принят',i))

def picture(key,alt,href=''):
    p = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{key}-dark.svg">'
         f'<img width="100%" src="assets/{key}-light.svg" alt="{escape(alt)}"></picture>')
    return f'<a href="https://github.com/{href}">{p}</a>' if href else p

def rect(x,y,w,h,c,r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="#{c}"/>'

def label(x,y,t,size,c,b=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="#{c}" font-weight="{b}">{escape(str(t))}</text>'

def save(key,h,body):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="{h}" viewBox="0 0 720 {h}" font-family="Arial, sans-serif">'
           +rect(0,0,720,h,line,20)+rect(1,1,718,h-2,bg,19)+body+'</svg>')
    (assets/f'{key}-{theme}.svg').write_text(svg,encoding='utf8')

icons = ['M0 -23L20 -11V11L0 23-20 11V-11ZM-20 -11L0 0 20 -11M0 0V23',
         'M-14 -14V-6Q-14 3 0 3T14 -6V-14M0 3V16M-19 -19h10v7h-10zM9 -19h10v7h-10zM-5 16h10v7h-10z',
         'M-23 -13H4M-10 -20V-13M-18 -9Q-14 3 0 8M-2 -13Q-6 4 -22 10M1 21L12 -7 23 21M6 12H18',
         'M-11 -14L-25 0-11 14M11 -14L25 0 11 14M5 -20L-5 20',
         'M-22 -14H-13M-3 -14H22M-13 -19H-3V-9H-13ZM-22 0H7M17 0H22M7 -5H17V5H7ZM-22 14H-8M2 14H22M-8 9H2V19H-8Z']
for theme in ['dark','light']:
    dark = theme=='dark'
    bg,line,fg,sub = ('16192e 313450 f6f5ff bfc5e1' if dark else 'f6f7ff dce0f2 181c3b 475173').split()
    colors = ('66ebd4 c1a2ff ffad86 80baff ff91bf' if dark else '007668 7343bc b44817 2765b5 b43169').split()
    for idx,(_,title,info,i) in enumerate(projects):
        c = colors[max(0,i-1)]
        body = f'<circle cx="60" cy="54" r="38" fill="#{c}" fill-opacity=".12"/>'
        body += (f'<g fill="none" stroke="#{c}" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round">'
                 f'<path transform="translate(60 54)" d="{icons[i]}"/><path d="M653 66l25-25m-21 0h21v21"/></g>')
        body += label(120,48,title,min(32,790//len(title)),fg,700)+label(121,82,info,24,c,600)
        save(f'project-{idx}',108,body)
    body = label(26,46,'Публичные события',31,fg,700)+label(596,46,sum(days.values()),34,colors[0],700)
    for x in range(30):
        h = round(90*days[29-x]/max(days.values(),default=1))
        body += rect(27+x*22,165-h,16,h+6,colors[0] if h else sub,3)
    body += label(26,211,(today-timedelta(days=29)).strftime('%d.%m'),25,sub)
    body += label(281,211,'30 дней · UTC',24,sub)+label(620,211,today.strftime('%d.%m'),25,sub)
    save('events',236,body)
    rows = langs.most_common()
    if len(rows)>5:
        rows = rows[:4]+[('Другие',sum(v for k,v in rows[4:]))]
    body = label(26,46,'Языки кода',31,fg,700)
    x=26
    for i,(name,count) in enumerate(rows):
        f=count/sum(langs.values())
        w=f*668
        body+=rect(x,72,w,20,colors[i])
        x+=w
        y=140+i*39
        body+=rect(27,y-19,17,17,colors[i],5)+label(61,y,name,26,fg)
        body+=label(568,y,f'{100*f:.2f} %'.replace('.',','),26,sub)
    if not rows:
        body+=label(26,90,'Нет данных GitHub',25,sub)
    save('languages',125+39*len(rows),body)

blocks = [picture('banner','Yola1147 · Game Developer · Unity / C#'),
          'Разрабатываю игры на Unity и пишу на C#. В открытом проекте BYDLO работаю с интерфейсом на Slint, локализацией и настройками приложения.']
for idx,(link,title,info,i) in enumerate(projects):
    if idx==0:
        blocks.append('## Проекты и pull requests')
    blocks.append(picture(f'project-{idx}',title+' · '+info,link))
blocks += ['## Активность на GitHub',picture('events',f'{sum(days.values())} событий за 30 дней'),
           'График учитывает до 300 последних событий из публичной ленты GitHub.',
           picture('languages',', '.join(k+' '+format(v/sum(langs.values()),'.2%') for k,v in rows)),
           'GitHub считает объём кода всех авторов в публичных репозиториях и форках. Репозиторий профиля исключён.',
           f'[Все репозитории](https://github.com/{owner}?tab=repositories) · Обновлено {today:%d.%m.%Y}']
Path('README.md').write_text('\n\n'.join(blocks)+'\n',encoding='utf8')
for file in assets.glob('project-*.svg'):
    if int(file.stem.split('-')[1])>=len(projects):
        file.unlink()
