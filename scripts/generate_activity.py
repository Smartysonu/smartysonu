"""Render the GitHub contribution calendar as a self-contained animated SVG."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

QUERY = '''query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date weekday contributionCount contributionLevel } } } } } }'''
PALETTE = {'NONE':'#142038','FIRST_QUARTILE':'#234f91','SECOND_QUARTILE':'#247bff','THIRD_QUARTILE':'#38bdf8','FOURTH_QUARTILE':'#a5f3fc'}

def fetch(login):
    token = os.environ.get('GITHUB_TOKEN')
    if not token:
        raise RuntimeError('GITHUB_TOKEN is required')
    request = Request('https://api.github.com/graphql', data=json.dumps({'query':QUERY,'variables':{'login':login}}).encode(), headers={'Authorization':f'Bearer {token}','Content-Type':'application/json','User-Agent':'Smartysonu-profile-activity'}, method='POST')
    with urlopen(request, timeout=45) as response:
        data = json.load(response)
    if data.get('errors') or not data.get('data',{}).get('user'):
        raise RuntimeError('GitHub GraphQL could not return the contribution calendar: '+str(data.get('errors','user unavailable')))
    return data['data']['user']['contributionsCollection']['contributionCalendar']

def render(calendar, login, demo=False):
    weeks = calendar['weeks']
    total = int(calendar['totalContributions'])
    if not 1 <= len(weeks) <= 54:
        raise ValueError('Unexpected number of weeks')
    step=16; size=12; x0=60; y0=142; width=len(weeks)*step-4
    active = sum(int(d['contributionCount'])>0 for week in weeks for d in week['contributionDays'])
    nodes=[]; labels=[]; month_seen=set()
    for col,week in enumerate(weeks):
        for day in week['contributionDays']:
            date=dt.date.fromisoformat(day['date']); count=int(day['contributionCount']); row=int(day['weekday'])
            x=x0+col*step; y=y0+row*step
            color=PALETTE.get(day.get('contributionLevel'),'#247bff') if count else PALETTE['NONE']
            nodes.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="3" fill="{color}" stroke="#233554" stroke-width="0.55"><title>{date.isoformat()}: {count} contributions</title></rect>')
            month=(date.year,date.month)
            if month not in month_seen:
                month_seen.add(month)
                if col==0 or date.day<=7:
                    # Avoid overlapping labels when a new month starts immediately after the first week.
                    if not labels or col-last_col>=3:
                        labels.append(f'<text x="{x}" y="130" class="mono" font-size="10" fill="#8494af">{date:%b}</text>');last_col=col
    legend=''.join(f'<rect x="{746+i*16}" y="274" width="12" height="12" rx="3" fill="{c}"/>' for i,c in enumerate(PALETTE.values()))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="940" height="330" viewBox="0 0 940 330" role="img" aria-label="GitHub contribution calendar for {escape(login)}: {total} contributions. Animated scanner is decorative.">
<title>Contribution activity — {escape(login)}</title>
<defs>
 <linearGradient id="edge"><stop stop-color="#ff354f"/><stop offset=".5" stop-color="#182647"/><stop offset="1" stop-color="#247bff"/></linearGradient>
 <linearGradient id="scan"><stop stop-color="#247bff" stop-opacity="0"/><stop offset=".65" stop-color="#247bff" stop-opacity=".16"/><stop offset="1" stop-color="#38bdf8" stop-opacity=".48"/></linearGradient>
 <pattern id="dots" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".65" fill="#94a3b8" opacity=".13"/></pattern>
 <clipPath id="calendar"><rect x="{x0}" y="{y0-3}" width="{width}" height="119" rx="3"/></clipPath>
 <style>.mono{{font-family:ui-monospace,monospace}} .body{{font-family:system-ui,sans-serif}} @media(prefers-reduced-motion:reduce){{.motion{{display:none}}}}</style>
</defs>
<rect x="1" y="1" width="938" height="328" rx="16" fill="#070c19" stroke="url(#edge)" stroke-width="1.4"/>
<rect x="2" y="2" width="936" height="326" rx="15" fill="url(#dots)"/>
<text x="36" y="33" class="mono" font-size="11" letter-spacing="1.4" fill="#64748b">05 / DEVELOPMENT ACTIVITY</text>
<text x="36" y="73" class="body" font-size="32" font-weight="800" fill="#f8fafc">EVERY DAY IS A NEW BUILD.</text>
<text x="36" y="96" class="mono" font-size="11" fill="#94a3b8">GITHUB ACTIVITY / LAST 12 MONTHS{' / DEMO DATA' if demo else ''}</text>
<rect x="730" y="24" width="174" height="73" rx="10" fill="#091022" stroke="#182647"/>
<text x="744" y="43" class="mono" font-size="10" fill="#94a3b8">CONTRIBUTIONS</text>
<text x="744" y="76" class="body" font-weight="800" font-size="31" fill="#38bdf8">{total:,}</text>
<text x="890" y="89" text-anchor="end" class="mono" font-size="9" fill="#94a3b8">{active} ACTIVE DAYS</text>
{''.join(labels)}
<g class="mono" fill="#64748b" font-size="9"><text x="30" y="167">Mon</text><text x="30" y="199">Wed</text><text x="30" y="231">Fri</text></g>
{''.join(nodes)}
<g clip-path="url(#calendar)" class="motion" pointer-events="none">
 <g transform="translate({x0-64} 0)"><animateTransform attributeName="transform" type="translate" from="{x0-64} 0" to="{x0+width+64} 0" dur="10s" repeatCount="indefinite"/>
 <rect x="-64" y="{y0-3}" width="64" height="119" fill="url(#scan)"/>
 <rect x="-1" y="{y0-3}" width="2" height="119" fill="#7dd3fc" opacity=".85"/>
 <circle cx="0" cy="{y0+55}" r="4" fill="#ff354f"/>
 </g>
</g>
<text x="36" y="284" class="mono" font-size="10" fill="#94a3b8">ACTIVITY LEVELS / EMPTY CELLS = NO RECORDED CONTRIBUTIONS</text>
<text x="711" y="284" class="mono" font-size="10" fill="#94a3b8">LESS</text>{legend}<text x="833" y="284" class="mono" font-size="10" fill="#94a3b8">MORE</text>
<path d="M36 300H904" stroke="#182647"/>
<text x="36" y="317" class="mono" font-size="9.5" letter-spacing=".7" fill="#64748b">LEARN / BUILD / IMPROVE</text>
<text x="904" y="317" text-anchor="end" class="mono" font-size="9.5" fill="#64748b">SCAN EFFECT IS DECORATIVE</text>
</svg>'''

def demo_calendar():
    end=dt.date(2026,12,16); start=end-dt.timedelta(days=364); weeks=[]
    for i in range(365):
        date=start+dt.timedelta(days=i); row=(date.weekday()+1)%7
        if i==0 or row==0: weeks.append({'contributionDays':[]})
        n=1 if i in {11,29,54,86,103,126,144,172,200,236,268,287,320,339,345,351,359,361,364} else 0
        if i in {345,351,359,364}: n+=3
        weeks[-1]['contributionDays'].append({'date':str(date),'weekday':row,'contributionCount':n,'contributionLevel':'SECOND_QUARTILE' if n>1 else 'FIRST_QUARTILE' if n else 'NONE'})
    return {'weeks':weeks,'totalContributions':sum(d['contributionCount'] for w in weeks for d in w['contributionDays'])}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--login',default=os.environ.get('GITHUB_REPOSITORY_OWNER','Smartysonu'));parser.add_argument('--output',default='dist/contribution-activity.svg');parser.add_argument('--demo',action='store_true');args=parser.parse_args()
    calendar=demo_calendar() if args.demo else fetch(args.login)
    output=Path(args.output);output.parent.mkdir(parents=True,exist_ok=True);output.write_text(render(calendar,args.login,args.demo),encoding='utf-8')
    print(f'Generated {output}')
