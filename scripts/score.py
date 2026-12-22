"""Read the CricHeroes score bar of a whole match as text (Windows built-in OCR), so nobody has to look at pictures.
  python score.py read <low.mp4>            samples every 2 s, writes <low.mp4>.bars.json (about 2 minutes a match, once)
  python score.py bat  <low.mp4> <name>     every FOUR/SIX of a batter: over, score before>after, time the bar changed
  python score.py bowl <low.mp4> <name>     every wicket while this bowler was on, with the time
  python score.py clips <low.mp4> <name> <match_dir>   the same as `bat`, and fills "clips" and "balls" in match.json
  python score.py list <low.mp4> [from to]  all bar changes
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
if __name__=='__main__':
    c,v=sys.argv[1:3]
    if c=='read':read(v)
    else:
        R=json.load(open(v+'.bars.json',encoding='utf8'))
        if c=='list':
            a,b=map(float,sys.argv[3:5]) if len(sys.argv)>4 else (0,1e9)
            for r in R:
                if a<=r['t']<=b:print(r['t'],r['over'],r['score'],'|',r['n1'],r['r1'],'|',r['n2'],r['r2'],'|',r['bowler'])
        else:
            real=lambda o:f'{int(o[:-2])-1}.6' if o and o.endswith('.0') else o # the bar shows 8.0 after ball 7.6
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
                    M['clips'][f'b{i:02d}']=dict(video_at=t-36,length=27,start=0,dur=27);M['balls'].append(dict(clip=f'b{i:02d}',over=o,before=a,after=b,runs=6 if b-a==6 else 4))
                json.dump(M,open(f,'w',encoding='utf8'),indent=1,ensure_ascii=False);print('wrote',len(Q),'balls to',f)
