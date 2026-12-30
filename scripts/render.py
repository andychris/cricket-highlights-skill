"""Cricket highlight renderer. Run: python render.py <match_dir> ig|yt [t1,t2,... = stills only] [--sharp]
match_dir holds match.json (facts, colours, clips), timeline.py (the edit; not needed for a batter with "balls", see batter.py), src/ and fr/ (made by prep.py).
Outputs out/<ig|yt>.mp4, or out/<ig|yt>_stills.png when times are given.
--nomusic: no song in the sound, cuts on the beat of match.json "song" (see SKILL.md); writes <ig|yt>_nomusic.*
--sharp uses the AI-sharpened 2x frames in sr/ (run sharpen.py first) and writes <ig|yt>_sharp.*; YouTube is then 4K.
W,H and all overlay positions stay in 1080p units; U scales them to the real output (PW,PH). See ../SKILL.md."""
import cv2,numpy as np,sys,subprocess,wave,math,functools,json,os
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import palettes
SHARP='--sharp' in sys.argv
if SHARP:sys.argv.remove('--sharp')
AUDIO='--audio' in sys.argv # only remake out/<name>.wav, to try other music without rendering pictures again
if AUDIO:sys.argv.remove('--audio')
NOMUSIC='--nomusic' in sys.argv # no song in the file: cut to match.json "song" (the user adds it in Instagram/YouTube), writes out/ig_nomusic.*
if NOMUSIC:sys.argv.remove('--nomusic')
PART=None
if '--part' in sys.argv:i=sys.argv.index('--part');PART=[int(x) for x in sys.argv[i+1].split('/')];del sys.argv[i:i+2];cv2.setNumThreads(4) # worker, started by the main run
DIR=sys.argv[1];V=sys.argv[2]=='ig';STILLS=[float(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else None
CFG=json.load(open(f'{DIR}/match.json',encoding='utf8'));os.makedirs(f'{DIR}/out',exist_ok=True)
if NOMUSIC:
    if 'song' not in CFG:sys.exit('--nomusic needs "song" in match.json: {"title","artist","bpm","from"}')
    CFG['music']=dict(CFG['song'],file=None) # timelines read the beat from CFG['music']
W,H=(1080,1920) if V else (1920,1080); FPS=30
K=2 if SHARP else 1;U=2 if SHARP and not V else 1;PW,PH=W*U,H*U;FR='sr' if SHARP else 'fr'
# BLUE/ORANGE/NAVY are roles: team colour, accent, dark
BLUE,ORANGE,NAVY=[tuple(CFG['colors'][k]) for k in('team','accent','dark')];WHITE=(255,255,255)
T0={k:c['start'] for k,c in CFG['clips'].items()}
LAST={k:len(os.listdir(f'{DIR}/fr/{k}'))-1 for k in T0}
if SHARP:
    for k in T0:
        if not os.path.isdir(f'{DIR}/sr/{k}') or len(os.listdir(f'{DIR}/sr/{k}'))!=LAST[k]+1:sys.exit(f'sr/{k} is missing or incomplete: run sharpen.py {DIR}')
cl=lambda x,a=0.,b=1.:max(a,min(b,x))
eo=lambda x:1-(1-cl(x))**3
ss=lambda x:cl(x)**2*(3-2*cl(x))
def back(x):
    x=cl(x)-1;return 1+2.4*x**3+1.4*x**2
# ---------- source
@functools.lru_cache(16 if SHARP else 80)
def raw(s,i):
    n=LAST[s];return cv2.cvtColor(cv2.imread(f'{DIR}/{FR}/{s}/{int(cl(i,0,n)):05d}.jpg'),cv2.COLOR_BGR2RGB)
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
@functools.lru_cache(6)
def flow(s,i):
    g=[cv2.cvtColor(cv2.resize(raw(s,k),(960,468)),cv2.COLOR_RGB2GRAY) for k in(i,i+1)]
    return cv2.resize(dis.calc(g[0],g[1],None),(1920*K,936*K))*2*K
gx,gy=np.meshgrid(np.arange(1920*K,dtype=np.float32),np.arange(936*K,dtype=np.float32))
def src(s,t,slow):
    x=(t-T0[s])*30;i=int(x+1e-4);a=x-i
    if not slow or a<.04:return raw(s,i if slow else int(round(x)))
    f=flow(s,i)
    A=cv2.remap(raw(s,i),gx-a*f[...,0],gy-a*f[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    B=cv2.remap(raw(s,i+1),gx+(1-a)*f[...,0],gy+(1-a)*f[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(A,1-a,B,a,0)
def kf(keys,t):
    if t<=keys[0][0]:return keys[0][1:]
    for a,b in zip(keys,keys[1:]):
        if t<=b[0]:
            p=ss((t-a[0])/(b[0]-a[0]));return [u+(v-u)*p for u,v in zip(a[1:],b[1:])]
    return keys[-1][1:]
def view(img,cx,cy,w,dx=0,dy=0):
    w=min(w,930*W/H);h=w*H/W;cx=cl(cx,w/2,1920-w/2);cy=cl(cy,h/2,934-h/2);k=PW/w/K
    M=np.float32([[k,0,PW/2-cx*K*k+dx*U],[0,k,PH/2-cy*K*k+dy*U]])
    o=cv2.warpAffine(img,M,(PW,PH),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
    return cv2.addWeighted(o,1.45,cv2.GaussianBlur(o,(0,0),2.2*U),-.45,0)
_x=np.arange(256)/255.;LUT=(np.clip(_x+.045*np.sin((_x-.5)*2*np.pi)+.03,0,1)*255).astype(np.uint8)
yy,xx=np.mgrid[0:PH,0:PW].astype(np.float32)/U
VIG=(1-.32*np.clip(np.hypot((xx-W/2)/(W*.75),(yy-H/2)/(H*.75)),0,1)**2.2)[...,None].astype(np.float32)
def grade(f):
    f=LUT[f].astype(np.float32);g=f.mean(2,keepdims=True);return (g+(f-g)*1.22)*VIG
# ---------- sprites
@functools.lru_cache(None)
def font(sz,wd=75):
    f=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',sz);f.set_variation_by_axes([700,wd]);return f
@functools.lru_cache(None)
def text(s,sz,col=WHITE,skew=.18,shadow=True,wd=75):
    sz=int(sz*U);f=font(sz,wd);b=f.getbbox(s);p=int(sz*.3);w,h=b[2]-b[0]+2*p,b[3]-b[1]+2*p
    im=Image.new('L',(w,h),0);ImageDraw.Draw(im).text((p-b[0],p-b[1]),s,font=f,fill=255)
    m=np.array(im);e=int(h*skew)
    m=cv2.warpAffine(m,np.float32([[1,-skew,e],[0,1,0]]),(w+e,h)).astype(np.float32)/255
    o=np.zeros(m.shape+(4,),np.float32)
    if shadow:
        d=max(2,sz//22);sh=cv2.GaussianBlur(np.roll(m,(d,d),(0,1)),(0,0),max(1.,sz/28))*.75
        a=m+sh*(1-m);o[...,3]=a;o[...,:3]=np.array(col,np.float32)*(m/np.maximum(a,1e-4))[...,None]
    else:o[...,3]=m;o[...,:3]=col
    return o
def blit(f,s,x,y,sc=1,al=1,anchor='c'):
    if al<=.01 or sc<=.02:return
    if abs(sc-1)>.004:s=cv2.resize(s,None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA if sc<1 else cv2.INTER_LINEAR)
    x*=U;y*=U;h,w=s.shape[:2];x=int(x-(w/2 if anchor=='c' else 0 if anchor=='l' else w));y=int(y-h/2)
    x0,y0,x1,y1=max(x,0),max(y,0),min(x+w,PW),min(y+h,PH)
    if x1<=x0 or y1<=y0:return
    q=s[y0-y:y1-y,x0-x:x1-x];a=q[...,3:]*al;r=f[y0:y1,x0:x1];r*=1-a;r+=q[...,:3]*a
def para(f,x,y,w,h,col,al=1,sk=.18):
    if w<2:return
    x,y,w,h=x*U,y*U,w*U,h*U;e=h*sk;pts=np.int32([[x+e,y],[x+w+e,y],[x+w,y+h],[x,y+h]])
    x0,x1=int(max(0,x-2)),int(min(PW,x+w+e+2));y0,y1=int(max(0,y)),int(min(PH,y+h+1))
    if x1<=x0 or y1<=y0:return
    m=np.zeros((y1-y0,x1-x0),np.uint8);cv2.fillPoly(m,[pts-[x0,y0]],255,cv2.LINE_AA)
    m=(m/255.*al)[...,None].astype(np.float32);r=f[y0:y1,x0:x1];r*=1-m;r+=np.array(col,np.float32)*m
def shade(f,y0,y1,a):
    g=np.clip((yy[:,:1]-y0)/(y1-y0),0,1)[...,None];f*=1-a*g
def textw(s,sz):b=font(sz).getbbox(s);return b[2]-b[0]
# ---------- overlays  (frame, t since start, dur)
rng=np.random.default_rng(4);P=rng.uniform(0,1,(70,5))
TOTALW=len(CFG['rows'])
def burst(L,y,sz,x0=None,accent=(),pips=0,lit=0): # big word with ring and sparks: WICKET!, FOUR, SIX, 100...
    X=W/2 if x0 is None else x0
    def o(f,t,d):
        out=1-ss((t-d+.25)/.25);shade(f,H*.45,H*.95,.6*eo(t/.2)*out)
        if t<.9: # ring + sparks
            lay=np.zeros((H//2,W//2,3),np.uint8);q=eo(t/.8);c=(int(X/2),int(y/2))
            cv2.ellipse(lay,c,(int(q*W*.36),int(q*W*.12)),0,0,360,ORANGE,max(1,int(9*(1-q))+1),cv2.LINE_AA)
            for p in P:
                an=p[0]*6.283;r=(80+p[1]*W*.5)*eo(t/(.4+p[2]*.5));px=c[0]+math.cos(an)*r;py=c[1]+math.sin(an)*r*.55+160*t*t
                cv2.line(lay,(int(px),int(py)),(int(px-math.cos(an)*14),int(py-math.sin(an)*9)),[ORANGE,WHITE,BLUE][int(p[3]*3)],2+int(p[4]*2),cv2.LINE_AA)
            f+=cv2.resize(lay,(PW,PH)).astype(np.float32)*(1-t/.9)
        ws=[textw(c,sz)+sz*.045 for c in L];x=X-sum(ws)/2
        for i,c in enumerate(L):
            q=(t-i*.035)/.2
            if q>0:blit(f,text(c,sz,ORANGE if i in accent else WHITE),x+ws[i]/2,y,(1+2.2*(1-eo(q)))*(1+.05*t),cl(q*2)*out)
            x+=ws[i]
        for k in range(pips):
            q=back((t-.35-k*.07)/.25) if t>.35+k*.07 else 0
            if q>0 and out>.02:
                r=sz*.085*q;para(f,X+(k-(pips-1)/2)*sz*.42-r*1.6,y+sz*.58-r,r*3.2,r*1.5,ORANGE if k<lit else (110,120,150),out)
    return o
def wicket(n,y):return burst('WICKET!',y,250 if V else 230,accent=(6,),pips=TOTALW,lit=n)
def four(y,x=None):return burst('FOUR',y,230 if V else 210,x)
def six(y,x=None):return burst('SIX',y,300 if V else 270,x,accent=(0,1,2))
def bug(before,after,sub,x,y,at,name=None,info=None): # batter's running score; flips at shot time `at`. sub: text or (before,after). List it after four()/six(), which darken the picture. name: default CFG['player']
    def o(f,t,d):
        w=600;h=104;para(f,x,y,w,h,BLUE,.95);para(f,x-9,y+h,w,48,ORANGE,.97)
        u=t-at;n=after if u>=0 else before;k=1+.55*math.exp(-u*7) if u>=0 else 1
        s=66
        nm=(name or CFG['player']).upper()
        while textw(nm,s)>w-240:s-=2
        blit(f,text(nm,s),x+18,y+h/2,1,1,'l');blit(f,text(str(n),92,ORANGE if 0<=u<.6 else WHITE),x+w-88,y+h/2+2,k)
        blit(f,text(sub if isinstance(sub,str) else sub[u>=0],34,NAVY,shadow=False),x+8,y+h+25,1,1,'l')
    return o
def milestone(big,line,y,x=None): # 50 / 100 with a caption bar under it
    X=W/2 if x is None else x;b=burst(big,y,(420 if V else 360),X,accent=range(len(big)))
    def o(f,t,d):
        b(f,t,d);q=eo((t-.35)/.3)*(1-ss((t-d+.25)/.25));w=textw(line,54)+90;yy_=y+(230 if V else 200)
        if q>0:para(f,X-w/2,yy_,w*q,84,BLUE,.96)
        if q>.7:blit(f,text(line,54),X+6,yy_+43,1,(q-.7)/.3)
    return o
def card(name,how,score,y,x0=None):
    x0=(60 if V else 90) if x0 is None else x0
    def o(f,t,d):
        q=eo(t/.35)*(1-ss((t-d+.25)/.25));w=800 if V else 820
        shade(f,H*.5,H,.45*q)
        para(f,x0-14,y,w*q+28,150,BLUE,.96);para(f,x0-14,y+150,w*eo((t-.1)/.35)*q+2,64,ORANGE,.97)
        if q>.6:
            a=cl((q-.6)/.4);s=96
            while textw(name,s)>w-290:s-=2
            blit(f,text(name,s),x0+6-30*(1-a),y+74,1,a,'l');blit(f,text(score,84),x0+w+20,y+76,1,a,'r')
            blit(f,text(how,40,NAVY,shadow=False),x0+8,y+181,1,a*cl((t-.2)/.2),'l')
    return o
def tag(s,x,y,sz=44,col=ORANGE,tc=NAVY):
    def o(f,t,d):
        q=eo(t/.3)*(1-ss((t-d+.2)/.2));w=textw(s,sz)+sz*1.1
        para(f,x,y,w*q,sz*1.5,col,.96)
        if q>.7:blit(f,text(s,sz,tc,shadow=False),x+w/2+sz*.13,y+sz*.75,1,(q-.7)/.3)
    return o
def replay(x,y):
    g=tag('SLOW-MO REPLAY',x,y,40,WHITE,NAVY)
    def o(f,t,d):
        g(f,t,d);b=int(H*(.045 if V else .06)*eo(t/.3));f[:b*U]*=.0;f[(H-b)*U:]*=.0
    return o
def slam(s,y,sz,col=WHITE,delay=0,x=None):
    def o(f,t,d):
        q=(t-delay)/.2
        if q>0:blit(f,text(s,sz,col),x or W/2,y,(1+1.6*(1-eo(q)))*(1+.03*t),cl(q*2)*(1-ss((t-d+.15)/.15)))
    return o
def player(px,py,r):  # spotlight + name tag over frozen frame
    m=np.exp(-((np.hypot(xx-px,(yy-py)*.62)/r)**4))[...,None].astype(np.float32)
    def o(f,t,d):
        q=eo(t/.18)*(1-ss((t-d+.15)/.15));f*=1-q*.72*(1-m)
        for k in range(2):
            lay=np.zeros((H,W,3),np.uint8);cv2.ellipse(lay,(int(px),int(py+r*1.12)),(int(r*(.75+.2*k)*q),int(r*(.17+.05*k)*q)),0,-90+t*260*(1-2*k),150+t*260*(1-2*k),ORANGE if k else WHITE,6-2*k,cv2.LINE_AA);f+=lay if U==1 else cv2.resize(lay,(PW,PH))
        y=H*.70 if V else H*.82
        w=640;x=W/2-w/2;para(f,x,y,w*q,130,BLUE,.97);para(f,x+30,y+130,(w-60)*q,52,ORANGE,.97)
        if q>.7:
            blit(f,text(CFG['player'],110),W/2+12,y+66,1,q);blit(f,text(CFG['role'],36,NAVY,shadow=False),W/2+8,y+156,1,q)
    return o
def title(lines):
    def o(f,t,d):
        f*=1-.62*eo(t/.2)
        for k in range(7):
            x=((k*.37+.1)%1)*W*1.3-W*.2+t*(160+60*(k%3));para(f,x,H*(.07+.135*k),W*.22,7,[BLUE,ORANGE][k%2],.55)
        for i,(s,y,sz,c,dl) in enumerate(lines):
            while sz>40 and textw(s,sz)>W*.9:sz-=4 # long titles shrink to fit
            q=(t-dl)/.28
            if q>0:
                e=back(q) if sz>150 else eo(q);blit(f,text(s,sz,c),W/2+(0 if sz>150 else (1-e)*(-1)**i*420),H*y,(.4+.6*e) if sz>150 else 1,cl(q*2))
    return o
def endcard(f,t,d):
    f*=1-.74*eo(t/.3);c=W/2
    yt=.20 if V else .13;k=1 if V else .82
    def ln(s,y,sz,col,dl):
        q=(t-dl)/.3
        if q>0:blit(f,text(s,int(sz*k),col),c,H*y,(.6+.4*back(q)),cl(q*2))
    ln(CFG['player'],yt,110,WHITE,.1)
    ln(CFG['figures'],.35 if V else .34,360,ORANGE,.25);ln(CFG['figures_line'],.475 if V else .51,56,WHITE,.5)
    R=CFG['rows'];w=820 if V else 1000;h=86 if V else 70
    for i,(a,b,s) in enumerate(R):
        q=eo((t-.7-i*.14)/.35);y=H*(.535 if V else .57)+i*(h+12);x=c-w/2-(1-q)*W
        if q>0:
            para(f,x,y,w,h,BLUE,.95);para(f,x+w-130,y,130,h,ORANGE,.97)
            blit(f,text(a,int(h*.62)),x+30,y+h/2,1,1,'l');blit(f,text(b,int(h*.46)),x+w*.6,y+h/2);blit(f,text(s,int(h*.62),NAVY,shadow=False),x+w-58,y+h/2)
    ln(CFG['result'],.72 if V else .865,50,WHITE,1.3)
    ln(CFG['scores'],.755 if V else .915,42,(170,195,255),1.45)
    ln(CFG['credit'],.79 if V else .958,30,(190,195,210),1.6)
def wipe(f,p): # p -1..1, covers fully at 0
    for k,c in enumerate([ORANGE,BLUE,NAVY]):
        w=W*1.5;x=-W*.25+(p*(1.0+.18*(k if p<0 else 2-k)))*W*1.75;para(f,x-H*.09,0,w,H,c,1)
# ---------- timeline
S=[];sfx=[];now=0.
def shot(s,a,b,cam,speed=1.,ov=(),hit=None,blur=0,trans=True,freeze=0,gain=1,punch=1):
    """cam keys at source time; overlays: (fn,start,dur) in shot time; hit: shot times of impacts; punch: strength of shake, flash and boom (use about .5 in fast montages)"""
    global now
    d=(b-a)/speed if not freeze else freeze
    S.append(dict(s=s,a=a,cam=cam,sp=speed,ov=ov,hit=hit or [],blur=blur,t0=now,d=d,tr=trans,fz=freeze,g=gain,pu=punch))
    for h in hit or []:sfx.append(('boom',now+h,punch))
    if trans and now>0:sfx.append(('whoosh',now-.22,1))
    now+=d
_run=lambda f:exec(compile(open(f,encoding='utf8').read(),f,'exec'),globals())
TEAM=bool(CFG.get('team_reel'))
STY=palettes.style(CFG,sys.argv[2])
if STY!='classic':_run(os.path.join(os.path.dirname(os.path.abspath(__file__)),'styles.py')) # TV look: neon (default), night or clean; "classic" is the first look
if CFG.get('balls'):_run(os.path.join(os.path.dirname(os.path.abspath(__file__)),'batter.py')) # ready-made batting edit
if os.path.exists(f'{DIR}/timeline.py'):_run(f'{DIR}/timeline.py')
elif CFG.get('full_match'):_run(os.path.join(os.path.dirname(os.path.abspath(__file__)),'fullmatch.py')) # whole match, YouTube
else:auto_team() if CFG.get('team_reel') else auto()
TOTAL=now;BEAT_FROM=S[min(CFG.get('beat_from_shot',3),len(S)-1)]['t0'];print('duration',round(TOTAL,2))
def render(T):
    i=max(k for k,s in enumerate(S) if s['t0']<=T+1e-6);s=S[i];t=T-s['t0'];ts=s['a']+(0 if s['fz'] else t*s['sp'])
    dx=dy=0;fl=0;z=1;sp=0
    for h in s['hit']:
        u=t-h
        if 0<=u<.5:
            e=math.exp(-u*9)*s['pu'];dx+=26*e*math.sin(u*95);dy+=20*e*math.cos(u*80);z*=1-.07*e;fl=max(fl,math.exp(-u*16)*.75*s['pu']);sp=int(14*e)
    if s['fz']:z*=1-.05*eo(t/s['fz'])
    cx,cy,w=kf(s['cam'],ts);img=view(src(s['s'],ts,s['sp']<1),cx,cy,w*z,dx,dy)
    if s['blur']:img=cv2.resize(cv2.GaussianBlur(cv2.resize(img,(W//4,H//4)),(0,0),s['blur']/4),(PW,PH))
    sp*=U
    if sp>1:img=np.dstack([np.roll(img[...,0],sp,1),img[...,1],np.roll(img[...,2],-sp,1)])
    f=grade(img)
    for fn,a,d in s['ov']:
        if a<=t<a+d:fn(f,t-a,d)
    if fl:f+=(255-f)*fl
    if s['tr'] and i and t<.24:wipe(f,t/.24)
    if i+1<len(S) and S[i+1]['tr'] and s['d']-t<.24:wipe(f,-(s['d']-t)/.24)
    if TOTAL-T<.35:f*=(TOTAL-T)/.35
    return np.clip(f,0,255).astype(np.uint8)
name=sys.argv[2]+('_sharp' if SHARP else '')+('_nomusic' if NOMUSIC else '')
if STILLS:
    ims=[cv2.resize(render(t),(W//4,H//4),interpolation=cv2.INTER_AREA) for t in STILLS];c=7 if V else 4
    while len(ims)%c:ims.append(ims[0]*0)
    cv2.imwrite(f'{DIR}/out/{name}_stills.png',cv2.cvtColor(np.vstack([np.hstack(ims[i:i+c]) for i in range(0,len(ims),c)]),cv2.COLOR_RGB2BGR));sys.exit()
NF=int(TOTAL*FPS);NP=int(os.environ.get('CRICKET_WORKERS') or (3 if SHARP else 6)) # sharpened workers hold 4K pictures: six ran the laptop out of memory
if PART: # render frames of one part, video only
    a,b=[NF*(PART[0]+k)//PART[1] for k in(0,1)]
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{PW}x{PH}','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-threads','4','-preset','medium','-crf','17','-maxrate',f'{20*U*U}M','-bufsize',f'{30*U*U}M','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',f'{DIR}/out/{name}_part{PART[0]}.mp4'],stdin=subprocess.PIPE)
    for n in range(a,b):p.stdin.write(render(n/FPS).tobytes())
    p.stdin.close();sys.exit(p.wait())
# ---------- audio
SR=48000;N=int(TOTAL*SR)+SR;mix=np.zeros((N,2),np.float32)
def add(x,t,g=1.):
    i=int(t*SR)
    if i<0:x=x[-i:];i=0
    x=x[:N-i];mix[i:i+len(x)]+=(x if x.ndim==2 else x[:,None])*g
for s in S:
    if s['g']<=0 or s['fz']:continue
    w=wave.open(f"{DIR}/src/{s['s']}.wav");w.setpos(int(s['a']*SR));x=np.frombuffer(w.readframes(int(s['d']*SR)),np.int16).reshape(-1,2).astype(np.float32)/32768
    x=x*min(6,.13/(np.sqrt((x**2).mean())+1e-5));n=1200;r=np.linspace(0,1,n)[:,None];x[:n]*=r;x[-n:]*=r[::-1];add(x,s['t0'],s['g'])
R=np.random.default_rng(1);tt=lambda d:np.arange(int(d*SR))/SR
def lp(x,a):
    X=np.fft.rfft(x);f=np.fft.rfftfreq(len(x),1/SR);return np.fft.irfft(X/(1+(f/a)**4),len(x))
def hp(x,a):return x-lp(x,a)
t=tt(1.3);boom=np.sin(2*np.pi*(42*t+11*(1-np.exp(-t*11))))*np.exp(-t*3.6)+lp(R.normal(0,1,len(t)),2200)*np.exp(-t*20)*.8
t=tt(.5);who=hp(lp(R.normal(0,1,len(t)),3500),500)*np.sin(np.pi*t/.5)**3*1.2
t=tt(.45);kick=np.sin(2*np.pi*(46*t+7*(1-np.exp(-t*26))))*np.exp(-t*8)
t=tt(.22);clap=hp(lp(R.normal(0,1,len(t)),6500),1000)*np.exp(-t*20)
t=tt(.06);hat=hp(R.normal(0,1,len(t)),7500)*np.exp(-t*75)
for k,a,g in sfx:add({'boom':boom,'whoosh':who}[k],a,{'boom':.6,'whoosh':.22}[k]*g)
EX=[] # timeline.py may set AUDIO_EXTRA=[(audio file, second, gain, duck)]: commentary or crowd over the edit; duck 0-1 lowers the music under it
for f,a,g,du in globals().get('AUDIO_EXTRA',[]):
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','2','-ar',str(SR),'-f','f32le','-'],check=True,capture_output=True).stdout,np.float32).reshape(-1,2)
    EX.append((x*(.15/(np.sqrt((x**2).mean())+1e-5)),a,g,du))
M=CFG.get('music') # {"file","from"(second in the track where the video starts),"bpm","level"}: a licensed track instead of the generated beat
if M and not NOMUSIC:
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(M.get('from',0)),'-i',M['file'] if os.path.isabs(M['file']) else f"{DIR}/{M['file']}" if os.path.exists(f"{DIR}/{M['file']}") else os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',M['file']),'-t',str(TOTAL),'-ac','2','-ar',str(SR),'-f','f32le','-'],check=True,capture_output=True).stdout,np.float32).reshape(-1,2)
    x=x*(.12*M.get('level',1)/(np.sqrt((x**2).mean())+1e-5));dk=np.ones(len(x),np.float32) # dips for a moment under each impact
    for k,a,g in sfx:
        if k=='boom':u=(np.arange(len(x))-a*SR)/SR;dk*=np.where(u<0,1,1-.45*g*np.exp(-np.maximum(u,0)*3)).astype(np.float32)
    for x2,a,g,du in EX:
        if du:
            i0=max(0,int((a-.15)*SR));i1=min(len(dk),int((a+len(x2)/SR+.4)*SR));u=np.arange(i0,i1)/SR
            dk[i0:i1]*=(1-du*np.clip(np.minimum((u-a+.15)/.15,(a+len(x2)/SR+.4-u)/.4),0,1)).astype(np.float32)
    if TOTAL-len(x)/SR>.05:print('music is shorter than the video by',round(TOTAL-len(x)/SR,1),'s')
    mix*=.75;add(x*dk[:,None],0)
for x2,a,g,du in EX:add(x2,a,g)
bt=60/140;start=TOTAL if M or NOMUSIC else BEAT_FROM;q=0;notes=[41.2,41.2,49,36.7]
while start+q*bt/2<TOTAL-1.2:
    a=start+q*bt/2;s16=q%16;add(hat,a,.06 if q%2 else .09)
    if s16 in(0,3,6,10):add(kick,a,.34)
    if s16 in(4,12):add(clap,a,.15)
    if s16 in(0,6,10):
        t=tt(bt*1.3);n=notes[(q//16)%4];add(np.tanh(1.8*np.sin(2*np.pi*n*2*t))*np.minimum(1,t*200)*np.exp(-t*3.2),a,.12)
    q+=1
mix=np.tanh(mix*1.1);fd=int(.5*SR);e=int(TOTAL*SR);mix[e-fd:e]*=np.linspace(1,0,fd)[:,None];mix=mix[:e]
w=wave.open(f'{DIR}/out/{name}.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32000).astype(np.int16).tobytes());w.close()
if AUDIO:sys.exit()
ws=[subprocess.Popen([sys.executable,__file__,DIR,sys.argv[2]]+['--sharp']*SHARP+['--nomusic']*NOMUSIC+['--part',f'{k}/{NP}'],stdout=subprocess.DEVNULL) for k in range(NP)]
if any([w.wait() for w in ws]):sys.exit('a render part failed')
parts=[f'{name}_part{k}.mp4' for k in range(NP)];open(f'{DIR}/out/{name}_parts.txt','w').write(''.join(f"file '{q}'\n" for q in parts))
r=subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-i',f'{DIR}/out/{name}_parts.txt','-i',f'{DIR}/out/{name}.wav','-map','0:v','-map','1:a','-c:v','copy','-af','loudnorm=I=-14:TP=-2:LRA=11,aresample=192000,alimiter=limit=0.63:level=disabled:attack=1,aresample=48000','-ar','48000','-c:a','aac','-b:a','256k','-movflags','+faststart','-shortest',f'{DIR}/out/{name}.mp4']).returncode
if r==0:
    for q in parts+[f'{name}_parts.txt']:os.remove(f'{DIR}/out/{q}')
print('exit',r)
