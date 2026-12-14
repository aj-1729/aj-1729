"""Hand-built SVG layouts; no scripts, external assets, or runtime web requests."""
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PALETTES = {'dark': ('#141414','#D6AE72','#F2E7D5'), 'light': ('#FBF7ED','#8B5E25','#29231B')}
W = 680

def esc(v):
    return escape(str(v), quote=True)

class SVG:
    def __init__(self, theme, h, title, desc):
        self.bg,self.gold,self.fg = PALETTES[theme]
        self.h = h
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" aria-labelledby="title desc">', f'<title id="title">{esc(title)}</title><desc id="desc">{esc(desc)}</desc>', f'''<defs>
<pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="{self.gold}" opacity=".07"/></pattern>
<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><path d="M0 0H4" stroke="{self.fg}" opacity=".035"/></pattern>
<filter id="glow" x="-50%" y="-100%" width="200%" height="300%"><feGaussianBlur stdDeviation="2"/></filter>
</defs>
<rect width="680" height="{h}" rx="10" fill="{self.bg}"/><rect width="680" height="{h}" rx="10" fill="url(#grid)"/><rect width="680" height="{h}" rx="10" fill="url(#scan)"/>
<path d="M18 49V18H81 M599 18H662V49 M18 {h-49}V{h-18}H81 M599 {h-18}H662V{h-49}" stroke="{self.gold}" stroke-opacity=".55" fill="none"/>
<g font-family="ui-monospace,SFMono-Regular,Consolas,Liberation Mono,monospace">''']
    def add(self, v): self.parts.append(v)
    def text(self,x,y,v,size=17,color=None,bold=False,anchor='start',opacity=1):
        self.add(f'<text x="{x}" y="{y}" fill="{color or self.fg}" font-size="{size}" font-weight="{"700" if bold else "400"}" text-anchor="{anchor}" opacity="{opacity}">{esc(v)}</text>')
    def line(self,x1,y1,x2,y2,opacity=.35):
        self.add(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{self.gold}" stroke-opacity="{opacity}" fill="none"/>')
    def rect(self,x,y,w,h,opacity=.055):
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{self.gold}" fill-opacity="{opacity}" stroke="{self.gold}" stroke-opacity=".4"/>')
    def dot(self,x,y,r=4): self.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{self.gold}"/>')
    def heading(self,left,right):
        self.text(33,43,left,14,self.gold,True)
        self.text(647,43,right,12,self.gold,anchor='end')
        self.line(33,58,647,58)
    def save(self,theme,name):
        path=ROOT/'assets'/theme/f'{name}.svg'; path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text('\n'.join(self.parts+['</g></svg>'])+'\n')

def value(v): return '—' if v is None else f'{v:,}' if isinstance(v,int) else str(v)
def status(d):
    if not d.get('updated'): return 'PENDING FIRST SYNC'
    return ('LAST GOOD / ' if d.get('stale') else 'SYNC / ') + d['updated']

def hero(theme):
    s=SVG(theme,342,'RADIX / 1729 — Ashwini Jha','AI and ML at BIT Mesra. Stylized boot sequence; not a real running service.')
    s.heading('RADIX // ENGINEERING NODE','ID:1729')
    s.add(f'<g fill="none" stroke="{s.gold}" opacity=".35"><path d="M510 65v20h48v32h76 M548 65v8h50v24h36 M646 170h-35v28h-42"/><circle cx="634" cy="117" r="3"/><circle cx="569" cy="198" r="3"/></g>')
    s.text(32,120,'ASHWINI JHA',45,bold=True)
    s.text(34,147,'OPEN SOURCE / BACKEND / ALGORITHMS',16,s.gold)
    s.text(34,179,'AI & ML  ·  BIT MESRA',19)
    s.line(34,194,646,194)
    # Static base stays legible when animation is not supported.
    for i,label in enumerate(['Mounting engineering modules','Connecting to Redis (visual boot)','Loading algorithm workspace']):
        y=222+i*27
        s.add(f'<g><animate attributeName="opacity" values=".2;.2;1;1" keyTimes="0;{.10+i*.12};{.18+i*.12};1" dur="5s" fill="freeze"/>')
        s.text(34,y,label,15)
        s.text(646,y,'[ OK ]',15,s.gold,anchor='end')
        s.add('</g>')
    s.rect(33,291,614,32)
    s.dot(46,307)
    s.text(59,312,'PROFILE READY  /  :1729',15,s.gold,True)
    s.add(f'<rect x="309" y="299" width="8" height="16" fill="{s.gold}"><animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;.45;.5;.95;1" dur="1.3s" repeatCount="indefinite"/></rect>')
    s.save(theme,'hero')

def network(theme,d):
    s=SVG(theme,335,'Upstream network','Public merged PRs, created issues, and submitted PRs; selected open-source ecosystems.')
    s.heading('UPSTREAM NETWORK','PUBLIC DATA')
    for i,(k,label) in enumerate([('merged','MERGED PRs'),('issues','ISSUES CREATED'),('prs','TOTAL PRs')]):
        x=34+i*209
        s.rect(x,75,194,83)
        s.text(x+13,99,label,13,s.gold)
        s.text(x+13,139,value(d.get(k)),32,bold=True)
    s.add(f'<path d="M340 210V229H133V249 M340 229V249 M340 229H547V249" fill="none" stroke="{s.gold}" opacity=".6"/>')
    s.rect(240,177,200,36)
    s.text(340,201,'aj-1729',18,bold=True,anchor='middle')
    for i,(owner,label) in enumerate([('langfuse','Langfuse'),('openscad','OpenSCAD'),('omegaup','omegaUp')]):
        x=34+i*209; s.rect(x,249,194,48)
        s.text(x+97,279,label,20,bold=True,anchor='middle')
        s.dot(x+97,249,3)
    s.text(34,318,status(d),12,s.gold)
    s.save(theme,'network')

def graph(s,history,x,y,w,h):
    s.line(x,y+h,x+w,y+h,.2)
    if not history:
        s.text(x+8,y+h-10,'No rating history available',13,s.gold); return
    lo,hi=min(history),max(history); span=max(hi-lo,1)
    pts=[(x+w*i/max(len(history)-1,1),y+h-8-(h-16)*(r-lo)/span) for i,r in enumerate(history)]
    if len(pts)>1:
        s.add(f'<polyline points="{" ".join(f"{a:.2f},{b:.2f}" for a,b in pts)}" stroke="{s.gold}" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    s.dot(*pts[-1],4)
    s.text(x+w,y-3,f'RANGE {lo}–{hi}',12,s.gold,anchor='end')

def benchmark(theme,key,d):
    lc=key=='leetcode'
    s=SVG(theme,342 if lc else 364,'LeetCode benchmarks' if lc else 'Codeforces benchmarks','Unique accepted problems, rating and contest history. Dashes mean data unavailable.')
    s.heading('LEETCODE / aj-1729' if lc else 'CODEFORCES / radix','BENCHMARK')
    s.text(34,120,value(d.get('solved')),47,bold=True)
    s.text(34,145,'UNIQUE PROBLEMS SOLVED',14,s.gold)
    if lc:
        for i,(label,k) in enumerate([('Easy','easy'),('Medium','medium'),('Hard','hard')]):
            x=34+i*209
            s.rect(x,163,194,43); s.text(x+10,190,label,15); s.text(x+181,190,value(d.get(k)),17,s.gold,True,'end')
        s.text(34,232,'Rating '+value(d.get('rating')),16)
        s.text(646,232,'Contests '+value(d.get('contests')),16,anchor='end')
        graph(s,d.get('history',[]),34,260,612,44)
    else:
        for i,(label,k) in enumerate([('RATING','rating'),('PEAK','max_rating'),('RATED CONTESTS','contests')]):
            x=34+i*209; s.rect(x,163,194,63)
            s.text(x+10,184,label,12,s.gold); s.text(x+10,211,value(d.get(k)),23,bold=True)
        diff=d.get('difficulty',{})
        s.text(34,249,'AC by rating: '+ '  /  '.join(f'{k} {value(diff.get(k))}' for k in ['800–1199','1200–1599','1600+','Unrated']),13)
        graph(s,d.get('history',[]),34,282,612,44)
    s.text(34,s.h-17,status(d),12,s.gold)
    s.save(theme,key)

def atcoder(theme,d):
    s=SVG(theme,133,'AtCoder benchmarks','Current algorithm contest rating and rated contests.')
    s.heading('ATCODER / barebone','BENCHMARK')
    s.text(34,88,'Rating '+value(d.get('rating')),19,bold=True)
    s.text(646,88,'Rated contests '+value(d.get('contests')),17,anchor='end')
    s.text(34,115,status(d),12,s.gold)
    s.save(theme,'atcoder')

def interests(theme):
    s=SVG(theme,343,'Engineering interests','Areas of learning and development, not proficiency ratings.')
    s.heading('ENGINEERING INTERESTS','RUNTIME MANIFEST')
    s.line(41,84,41,308,.7)
    for i,(title,detail) in enumerate([('Backend & full-stack','Node.js / Express / PostgreSQL / Redis'),('AI engineering','LLM systems / observability / machine learning'),('Cloud & infrastructure','Linux / Docker / Kubernetes'),('Algorithms','C++ / STL / DSA / competitive programming'),('Open source','Codebase exploration / debugging / upstream fixes')]):
        y=96+i*53; s.dot(41,y-5,4); s.line(45,y-5,65,y-5)
        s.text(72,y,title,19,bold=True); s.text(72,y+21,detail,14,s.gold)
    s.save(theme,'interests')

def community(theme):
    s=SVG(theme,223,'Community roles','General Secretary, IET On Campus BIT Mesra; Technical Head, IEEE.')
    s.heading('COMMUNITY ROLES','LEADERSHIP')
    for i,(abbr,role,org) in enumerate([('IET','General Secretary','IET On Campus / BIT Mesra'),('IEEE','Technical Head','IEEE')]):
        y=75+i*67; s.rect(34,y,612,57); s.rect(43,y+9,75,39)
        s.text(80,y+34,abbr,17,s.gold,True,'middle'); s.text(135,y+24,role,20,bold=True); s.text(135,y+44,org,14)
    s.save(theme,'community')

def snake_placeholder(theme):
    path=ROOT/'assets'/theme/'snake.svg'
    if path.exists(): return
    s=SVG(theme,105,'Contribution daemon pending','The contribution animation will appear after the first successful GitHub Actions run.')
    s.heading('CONTRIBUTION DAEMON','WAITING')
    s.text(34,85,'$ ./consume-logs  -- awaiting first sync',17,s.gold)
    s.save(theme,'snake')

def render_all(stats):
    for theme in PALETTES:
        hero(theme); network(theme,stats.get('github',{}))
        for k in ('leetcode','codeforces'): benchmark(theme,k,stats.get(k,{}))
        atcoder(theme,stats.get('atcoder',{})); interests(theme); community(theme); snake_placeholder(theme)
