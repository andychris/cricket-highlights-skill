"""Read the CricHeroes score bar of a whole match as text (Windows built-in OCR), so nobody has to look at pictures.
  python score.py read <low.mp4>            samples every 2 s, writes <low.mp4>.bars.json (about 2 minutes a match, once)
  python score.py bat  <low.mp4> <name>     every FOUR/SIX of a batter: over, score before>after, time the bar changed
  python score.py bowl <low.mp4> <name>     every wicket while this bowler was on, with the time
  python score.py clips <low.mp4> <name> <match_dir>   the same as `bat`, and fills "clips" and "balls" in match.json
  python score.py facts <low.mp4> <match_dir>   score-bar facts for every ball: faced, team score, this over, runs needed (clips and pick do it too)
  python score.py list <low.mp4> [from to]  all bar changes
  python score.py match <low.mp4>           every boundary and wicket of both innings, numbered (for a whole-team reel)
  python score.py pick <low.mp4> <match_dir> 3,7,12,...   fills "clips" and "balls" in match.json with those moments (kind four/six/wicket, who)
The bar changes 6-30 s AFTER the ball. Check the totals against the scorecard: it prints what it could not read."""
import sys,json,subprocess,os,re,tempfile,shutil,glob
import cv2,numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__));Z=4
# cells of the 640x46 strip at the bottom of the 360p picture: x0,x1,y0,y1
CELL=dict(r1=(154,197,6,20),r2=(154,197,20,34),score=(286,322,3,18),over=(338,365,3,18),fig=(538,591,4,19));NAME=dict(n1=(49,160,6,20),n2=(49,160,20,34),bowler=(409,520,4,19))
def ocr(imgs):
    t=tempfile.mkdtemp();P=[]
    for i,m in enumerate(imgs):cv2.imwrite(f'{t}/{i}.png',m);P.append(os.path.abspath(f'{t}/{i}.png'))
    open(f'{t}/l.txt','w').write('\n'.join(P));o=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',f'{HERE}/ocr.ps1',f'{t}/l.txt'],capture_output=True,text=True,encoding='utf8',errors='replace')
    if not imgs:sys.exit('no score bar found: is this a CricHeroes stream at 640x360?')
    if o.returncode or not o.stdout:sys.exit('OCR failed: '+o.stderr[-400:])
    R=[]
    for l in o.stdout.splitlines():
        if l.startswith('#'):R.append([])
        elif l.count(' ')>=2:x,y,w=l.split(' ',2);R[-1].append((int(x),int(y),w))
    shutil.rmtree(t);return R
def cell(m,b):
    x0,x1,y0,y1=b;g=cv2.cvtColor(m[y0:y1,x0:x1],cv2.COLOR_BGR2GRAY)
    if np.median(g)<150:g=255-g # white on blue or orange
    g=cv2.normalize(g.astype(np.float32),None,0,255,cv2.NORM_MINMAX).astype(np.uint8);return cv2.resize(g,None,fx=Z,fy=Z,interpolation=cv2.INTER_CUBIC)
def table(bars,cells,label): # one line per bar, cells in columns; returns the words of each cell
    out=[dict() for _ in bars];h=22*Z;xs={};x=60*Z
    for k,b in cells.items():xs[k]=x;x+=(b[1]-b[0]+10)*Z
    pages=[];per=24
    for p in range(0,len(bars),per):
        im=np.full((h*per,x),255,np.uint8)
        for i,m in enumerate(bars[p:p+per]):
            if label:cv2.putText(im,'Row 88',(8,i*h+56),0,1.6,0,4) # gives every line enough text to be found
            for k,b in cells.items():c=cell(m,b);im[i*h+12:i*h+12+c.shape[0],xs[k]:xs[k]+c.shape[1]]=c
        pages.append(im)
    for p,W in enumerate(ocr(pages)):
        for x,y,w in sorted(W):
            i=p*per+y//h;k=[k for k in xs if x>=xs[k]-8]
            if k and i<len(bars):out[i][k[-1]]=(out[i].get(k[-1],'')+' '+w).strip()
    return out
def glyphs(c): # each character of a cell as a small picture (shape, size and height on the line), left to right
    M=(c<140).astype(np.uint8);H=c.shape[0];o=[];box=[]
    for x,y,w,h,a in sorted(map(tuple,cv2.connectedComponentsWithStats(M,connectivity=8)[2][1:])):
        if a<20 or x<2:continue
        if h>20 and w>.95*h: # two characters touch ("4-"): cut where there is least ink
            q=x+int(w*.5)+int(M[y:y+h,x+int(w*.5):x+int(w*.8)].sum(0).argmin())
            for u,v in((x,q),(q,x+w)):r=np.flatnonzero(M[y:y+h,u:v].any(1));box.append((u,y+r[0],v-u,r[-1]-r[0]+1))
        else:box.append((x,y,w,h))
    for x,y,w,h in box:o.append(np.append(cv2.resize(255-c[y:y+h,x:x+w],(12,18),interpolation=cv2.INTER_AREA).ravel()/255.,[2*h/H,2*w/H,2*(y+h)/H]*8))
    return o
def num(s):return s.translate(str.maketrans('OoQlI|SB','00011158')) if s else ''
def read(v):
    D=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',v],capture_output=True,text=True).stdout);n=int(D//12+1)*2;t=tempfile.mkdtemp()
    def part(k):subprocess.run(['ffmpeg','-v','error','-ss',str(k*n),'-i',v,'-t',str(n),'-an','-vf','fps=0.5,crop=640:46:0:312',f'{t}/{k}_%05d.png'],check=True)
    with ThreadPoolExecutor(6) as P:list(P.map(part,range(6)))
    F=[(k*n+2*i,f) for k in range(6) for i,f in enumerate(sorted(glob.glob(f'{t}/{k}_*.png')))];keep=[];p=None;last=None
    for s,f in F: # keep a bar when its numbers changed and it stood still for 2 samples
        m=cv2.imread(f);w=m[6:34,52:194];o=m[5:15,328:336].reshape(-1,3).astype(int).mean(0);ok=(w.min(2)>200).mean()>.45 and o[2]-o[0]>90 # white name box and orange over box are there
        g=np.hstack([cv2.cvtColor(m[4:34,160:197],cv2.COLOR_BGR2GRAY),cv2.resize(cv2.cvtColor(np.hstack([m[3:18,286:322],m[3:18,338:365]]),cv2.COLOR_BGR2GRAY),(63,30))]).astype(int) if ok else None
        if ok and last is not None and np.abs(g-last).mean()<5 and (p is None or np.abs(g-p).max()>90):keep.append((s,m));p=g
        last=g
    shutil.rmtree(t);B=[m for _,m in keep];A=table(B,CELL,True);N=table(B,NAME,False);R=[]
    pat=dict(r1=r'(\d+) *\( *(\d+)',r2=r'(\d+) *\( *(\d+)',score=r'(\d+) *[-–] *(\d+)',over=r'(\d+)[., ]+(\d)')
    val=lambda k,x:(lambda q:[int(q[1]),int(q[2])] if q else None)(re.search(pat[k],num(x)))
    R=[dict(t=s,n1=b.get('n1',''),n2=b.get('n2',''),bowler=b.get('bowler',''),**{k:val(k,a.get(k)) for k in pat}) for (s,m),a,b in zip(keep,A,N)]
    for k in pat: # Windows skips very short text: learn the digit shapes from what it did read in this match, then read the rest
        fmt={'score':'%d-%d','over':'%d.%d'}.get(k,'%d(%d)');X=[];Y=[]
        for r,m in zip(R,B):
            if r[k]:
                g=glyphs(cell(m,CELL[k]));w=fmt%tuple(r[k])
                if len(g)==len(w):X+=g;Y+=w
        if not X:continue
        X=np.array(X);Y=np.array(Y)
        for r,m in zip(R,B):
            g=[] if r[k] else glyphs(cell(m,CELL[k]))
            if g:
                D=((X[None]-np.array(g)[:,None])**2).mean(2)
                if D.min(1).max()<.03:r[k]=val(k,''.join(Y[D.argmin(1)]))
    for r in R:r['over']='%d.%d'%tuple(r['over']) if r['over'] else None
    json.dump(R,open(v+'.bars.json','w',encoding='utf8'));print(len(R),'bars;','unread: '+', '.join(f"{k} {sum(r[k] is None for r in R)}" for k in('r1','r2','score','over')))
    return R
def facts(R,M): # what the bar showed just BEFORE each ball; a fact that does not add up is left out. Runs needed: put "overs": 30 in match.json ("target" if it was not first innings + 1)
    cut=next((i for i in range(1,len(R)) if R[i]['score'] and re.match(r'0\.',R[i]['over'] or '') and any(p['score'] and R[i]['score'][0]<p['score'][0]-20 for p in R[max(0,i-3):i])),len(R))
    bn=lambda r:int(r['over'].split('.')[0])*6+int(r['over'][-1]) if r['over'] else None;got=dict.fromkeys(('faced','score','over_balls','need'),0);clean=lambda n:re.sub(r'\W','',n or '').lower()
    first=[r['score'][0] for r in R[:cut] if r['score']][-3:];target=M.get('target') or (max(first)+1 if first and cut<len(R) and max(first)-min(first)<=20 else None)
    for q in M['balls']:
        w=q.get('kind')=='wicket';t=q.get('bar') or M['clips'][q['clip']]['video_at']+(45 if w else 36);i=next((i for i,r in enumerate(R) if r['t']==t),None)
        if i is None:continue
        for k in got:q.pop(k,None)
        r=R[i];run=q.get('runs') or 0;b=bn(r);s=r['score'];q['bar']=t
        x=next((v for v in(r['r1'],r['r2']) if v and q.get('after') is not None and v[0]==q['after']),None)
        if x and x[1]:q['faced']=x[1]-1
        if not s or not b:continue
        s0=[s[0]-run,s[1]-w];p=R[i-1] if i else None
        if p and p['score']==s0 and bn(p)==b-1:q['score']='%d/%d'%tuple(s0) # one legal ball since the last bar, runs agree
        if 'score' not in q:continue
        o=(b-1)//6*6;D=[];j=i-1 # walk back to the start of the over, one legal ball at a time
        while j>=0 and bn(R[j]) is not None and bn(R[j])>o:
            a,z=R[j-1] if j else None,R[j]
            if not a or not a['score'] or not z['score'] or bn(a)!=bn(z)-1:D=None;break
            ds,dw=z['score'][0]-a['score'][0],z['score'][1]-a['score'][1]
            if not 0<=ds<=6 or dw not in(0,1):D=None;break
            D.insert(0,'W' if dw else str(ds));j-=1
        if D is not None and len(D)==b-1-o and j>=0 and bn(R[j])==o or b==1:q['over_balls']=D or []
        if i>=cut and target and M.get('overs') and target>s0[0]:q['need']=[target-s0[0],M['overs']*6-b+1]
    for q in M['balls']:
        for k in got:got[k]+=k in q
    print('score-bar facts:',', '.join(f'{k} {n}/{len(M["balls"])}' for k,n in got.items()),'- missing ones are not shown'+('' if M.get('overs') else '; for runs needed put "overs" in match.json'))
if __name__=='__main__':
    c,v=sys.argv[1:3]
    if c=='read':read(v)
    else:
        R=json.load(open(v+'.bars.json',encoding='utf8'))
        if c=='facts':
            f=sys.argv[3]+'/match.json';M=json.load(open(f,encoding='utf8'));facts(R,M);json.dump(M,open(f,'w',encoding='utf8'),indent=1,ensure_ascii=False);sys.exit()
        if c in('match','pick'):
            real=lambda o:f'{int(o[:-2])-1}.6' if o and o.endswith('.0') else o or '?';E=[];inn=1;p=None;bat={};pr=None
            nm=lambda s:re.sub(r'[^\w .]','',s or '').strip()
            for r in R:
                s=r['score']
                if not s:continue
                if p and s[0]<p[0]-20:
                    if not re.match(r'0\.',r['over'] or ''):continue # a misread score, not a new innings
                    inn+=1;p=None;bat={}
                for n,x in((r['n1'],r['r1']),(r['n2'],r['r2'])):
                    n=nm(n)
                    if not n or not x:continue
                    q=bat.get(n)
                    if q and 0<x[0]-q[0]<=40 and x[0]>=q[0]:
                        d=x[0]-q[0]
                        if d in(4,6) and p and s[0]-p[0]>=d:E.append(dict(inn=inn,kind='six' if d==6 else 'four',over=real(r['over']),t=r['t'],who=n,before=q[0],after=x[0],score=f'{s[0]}/{s[1]}'))
                    if not q or x[0]>=q[0]:bat[n]=x
                if p and s[1]==p[1]+1 and 0<=s[0]-p[0]<=7:E.append(dict(inn=inn,kind='wicket',over=real(r['over']),t=r['t'],who=nm(r['bowler']),before=None,after=None,score=f'{s[0]}/{s[1]}',out_from=f"{nm(pr['n1'])} {pr['r1']}, {nm(pr['n2'])} {pr['r2']}" if pr else '',pr=pr))
                if not p or 0<=s[1]-p[1]<=1 and s[0]>=p[0]:p=s
                if r['n1'] and r['n2']:
                    w=next((e for e in reversed(E) if e['kind']=='wicket' and e['inn']==inn and 'pr' in e),None)
                    if w and w['t']<r['t']: # the out batter is the one who left the bar
                        now_=(nm(r['n1']),nm(r['n2']));gone=[(nm(w['pr'][f'n{j}']),w['pr'][f'r{j}']) for j in(1,2) if nm(w['pr'][f'n{j}']) not in now_]
                        if len(gone)==1:w['out']=gone[0][0];w['out_score']=f"{gone[0][1][0]} ({gone[0][1][1]})" if gone[0][1] else ''
                        del w['pr']
                    pr=r
            if c=='match':
                for i,e in enumerate(E,1):print(f"{i:3d}  inn {e['inn']}  {e['over'] or '?':>5}  {e['kind'].upper():6}  {e['who']}"+(f" {e['before']}>{e['after']}" if e['before'] is not None else f"  (bowler) out: {e.get('out','?')} {e.get('out_score','')}")+f"  team {e['score']}  bar at {e['t']}")
                for k in range(1,inn+1):print(f'innings {k}:',sum(e['inn']==k and e['kind']=='four' for e in E),'fours,',sum(e['inn']==k and e['kind']=='six' for e in E),'sixes,',sum(e['inn']==k and e['kind']=='wicket' for e in E),'wickets - compare with the scorecard')
            else:
                f=sys.argv[3]+'/match.json';M=json.load(open(f,encoding='utf8'));M['clips']={};M['balls']=[]
                for i in map(int,sys.argv[4].split(',')):
                    e=E[i-1];k=f"{'w' if e['kind']=='wicket' else 'b'}{i:03d}";w=e['kind']=='wicket'
                    M['clips'][k]=dict(video_at=e['t']-(45 if w else 36),length=60 if w else 27,start=0,dur=60 if w else 27)
                    M['balls'].append(dict(clip=k,inn=e['inn'],bar=e['t'],kind=e['kind'],over=e['over'],who=e['who'],before=e['before'],after=e['after'],runs={'four':4,'six':6}.get(e['kind'],0),team=e['score'],**({'card':[e.get('out','?'),'b '+e['who'],e.get('out_score','')]} if w else {}))) # check the card against the scorecard (how out)
                facts(R,M);json.dump(M,open(f,'w',encoding='utf8'),indent=1,ensure_ascii=False);print('wrote',len(M['balls']),'moments to',f)
            sys.exit()
        if c=='list':
            a,b=map(float,sys.argv[3:5]) if len(sys.argv)>4 else (0,1e9)
            for r in R:
                if a<=r['t']<=b:print(r['t'],r['over'],r['score'],'|',r['n1'],r['r1'],'|',r['n2'],r['r2'],'|',r['bowler'])
        else:
            real=lambda o:f'{int(o[:-2])-1}.6' if o and o.endswith('.0') else o or '?' # the bar shows 8.0 after ball 7.6
            who=re.sub(r'\W','',sys.argv[3].lower());has=lambda n:who in re.sub(r'\W','',n.lower());p=None;tot=[0,0];Q=[]
            for r in R:
                if c!='bowl':
                    x=r['r1'] if has(r['n1']) else r['r2'] if has(r['n2']) else None
                    if not x or (p and (x[0]<p[0] or x[0]-p[0]>40)):continue # not batting, or misread
                    d=x[0]-(p[0] if p else 0)
                    if d>=4:n=x[1]-(p[1] if p else 0);print(f"{real(r['over'])}  {'FOUR' if d==4 else 'SIX' if d==6 else f'+{d} in {n} balls: look closer'}  {x[0]-d}>{x[0]} ({x[1]})  bar at {r['t']}");tot[0]+=d==4;tot[1]+=d==6;Q.append((real(r['over']),x[0]-d,x[0],r['t']))
                    p=x
                elif r['score']:
                    if p and r['score'][1]==p[1]+1 and has(r['bowler']):print(f"{real(r['over'])}  WICKET  {r['score'][0]}/{r['score'][1]}  {b0}  bar at {r['t']}");tot[0]+=1
                    if not p or 0<=r['score'][1]-p[1]<=1 or r['score'][0]<p[0]:p=r['score'];b0=f"{r['n1']} {r['r1']}, {r['n2']} {r['r2']}"
            print(f"last seen {p}; {tot[0]} fours, {tot[1]} sixes" if c!='bowl' else f'{tot[0]} wickets',"- compare with the scorecard")
            if c=='clips':
                f=sys.argv[4]+'/match.json';M=json.load(open(f,encoding='utf8'));M['clips']={};M['balls']=[]
                for i,(o,a,b,t) in enumerate(Q,1):
                    M['clips'][f'b{i:02d}']=dict(video_at=t-36,length=27,start=0,dur=27);M['balls'].append(dict(clip=f'b{i:02d}',bar=t,over=o,before=a,after=b,runs=6 if b-a==6 else 4))
                facts(R,M);json.dump(M,open(f,'w',encoding='utf8'),indent=1,ensure_ascii=False);print('wrote',len(Q),'balls to',f)
