# TV looks, run by render.py. match.json "style": "neon" (default), "night", "clean"; "classic" = the first look, without this file. Colours: palettes.py.
# It replaces the overlays of render.py with the same names and arguments, so batter.py, fullmatch.py and every timeline.py work with any look.
#   night: dark glass panels, team-colour glow, rolling numbers, light sweep   clean: slim flat strip, small flags   neon: outlined letters, fast
# Optional facts, from the scorecard or the stream's score bar only; a piece whose fact is missing is simply not shown:
#   per ball, as they stood BEFORE it: "faced" 22, "score" "111/4", "over_balls" ["1","1"], "need" [133,100]   `score.py facts` fills them.
#   match.json: "brand" (word on the wipe), "short" (PCC), "badge" (round png; default badges/<clip>.png, cut from the stream's bar by prep.py frames)
INK=(9,12,24);GREY=(178,188,208);LIME,PINK,CYAN,GLOW,DEEP=palettes.palette(CFG) or palettes.P['lime'];PANEL=palettes.mix(DEEP,(0,0,0),.5)
if CFG.get('palette') and STY!='neon':ORANGE,BLUE=LIME,PINK
RED=(232,38,52)
mixc=lambda a,b,q:tuple(u+(v-u)*q for u,v in zip(a,b))
lum=lambda c:.3*c[0]+.59*c[1]+.11*c[2]
on=lambda c:INK if lum(c)>150 else WHITE # readable text colour on c
TEAMC=mixc(BLUE,WHITE,.35) if lum(BLUE)<50 else BLUE
# ---------- drawing
FACES=dict(cond=('bahnschrift.ttf',(700,75)),wide=('bahnschrift.ttf',(700,100)),black=('seguibl.ttf',None),sans=('segoeuib.ttf',None),imp=('impact.ttf',None))
@functools.lru_cache(None)
def face(sz,kind):
    n,ax=FACES[kind];q=ImageFont.truetype('C:/Windows/Fonts/'+n,sz)
    if ax:q.set_variation_by_axes(list(ax))
    return q
def tw(s,sz,kind='cond'):return face(int(sz*U),kind).getlength(s)/U
def fit(s,sz,w,kind='cond'): # largest size up to sz that keeps s within w
    while sz>18 and tw(s,sz,kind)>w:sz-=2
    return sz
@functools.lru_cache(400)
def glyphs(s,sz,col,kind,skew,stroke,scol,hollow,shadow): # text sprite; vertical centre = middle of a capital letter, whatever the text
    sz=int(sz*U);st=int(stroke*U);q=face(sz,kind);a=q.getbbox('H');p=int(sz*.3)+st;w=int(q.getlength(s))+2*p;h=a[3]-a[1]+2*p
    def mask(k):
        im=Image.new('L',(w,h),0);ImageDraw.Draw(im).text((p,p-a[1]),s,font=q,fill=255,stroke_width=k,stroke_fill=255);m=np.array(im)
        e=int(h*skew);return (cv2.warpAffine(m,np.float32([[1,-skew,e],[0,1,0]]),(w+e,h)) if skew else m).astype(np.float32)/255
    m=mask(0);o=np.zeros(m.shape+(4,),np.float32);full=mask(st) if st else m
    c=np.array(col,np.float32)*m[...,None]+np.array(scol or col,np.float32)*(1-m[...,None]) if st else np.broadcast_to(np.array(col,np.float32),m.shape+(3,))
    al=np.clip(full-m,0,1) if hollow else full
    if shadow:
        d=max(2,sz//24);sh=cv2.GaussianBlur(np.roll(al,(d,d),(0,1)),(0,0),max(1.,sz/16))*.6;t=al+sh*(1-al);o[...,:3]=c*(al/np.maximum(t,1e-4))[...,None];o[...,3]=t
    else:o[...,:3]=c;o[...,3]=al
    return o,p/U
def put(f,s,x,y,sz,col=WHITE,kind='cond',anchor='c',al=1,sc=1,skew=0,stroke=0,scol=None,hollow=False,shadow=False,sweep=None):
    if al<=.01 or not s:return
    g,p=glyphs(s,sz,tuple(col),kind,skew,stroke,scol,hollow,shadow)
    if sweep is not None and -.2<sweep<1.2: # band of light crossing the word
        X=np.arange(g.shape[1])/g.shape[1];Y=np.arange(g.shape[0])/g.shape[0];b=np.exp(-((X[None]+.12*Y[:,None]-sweep)/.07)**2)[...,None]
        g=g.copy();g[...,:3]+=(255-g[...,:3])*b*.95
    blit(f,g,x+(-p if anchor=='l' else p if anchor=='r' else 0),y,sc,al,anchor)
@functools.lru_cache(300)
def rmask(w,h,r,sl): # rounded (r) or slanted (sl) box, antialiased
    im=Image.new('L',((w+sl)*2,h*2),0);d=ImageDraw.Draw(im)
    if sl:d.polygon([(sl*2,0),((w+sl)*2,0),(w*2,h*2),(0,h*2)],fill=255)
    else:d.rounded_rectangle((0,0,w*2-1,h*2-1),r*2,fill=255)
    return np.array(im.resize((w+sl,h),Image.LANCZOS)).astype(np.float32)/255
def box(f,x,y,w,h,col,al=1,r=0,q=1,col2=None,glass=False,slant=0,down=False): # q: part revealed from the left; col2: gradient to the right (down: to the bottom); glass: blur what is behind
    if q<=0 or al<=.01 or w<1 or h<1:return
    x,y,w,h,r,sl=[int(round(v*U)) for v in(x,y,w,h,r,slant)];m=rmask(max(1,w),max(1,h),min(r,h//2,w//2),sl)
    x0,y0,x1,y1=max(x,0),max(y,0),min(x+int((w+sl)*cl(q)),PW),min(y+h,PH)
    if x1<=x0 or y1<=y0:return
    m=m[y0-y:y1-y,x0-x:x1-x,None];z=f[y0:y1,x0:x1]
    c=np.array(col,np.float32)
    if col2 is not None:
        g=(np.linspace(0,1,h)[y0-y:y1-y,None,None] if down else np.linspace(0,1,w+sl)[None,x0-x:x1-x,None]).astype(np.float32);c=c*(1-g)+np.array(col2,np.float32)*g
    if glass:
        k=cv2.GaussianBlur(cv2.resize(z,(max(1,z.shape[1]//8),max(1,z.shape[0]//8)),interpolation=cv2.INTER_AREA),(0,0),3);k=cv2.resize(k,(z.shape[1],z.shape[0]))
        z+=(k*(1-al)+c*al-z)*m*min(1,q*3)
    else:z+=(c-z)*m*al
@functools.lru_cache(100)
def gmask(w,h,sg):
    p=int(sg*3);m=np.zeros((h+2*p,w+2*p),np.float32);m[p:p+h,p:p+w]=1;return cv2.GaussianBlur(m,(0,0),sg),p
def glow(f,x,y,w,h,col,al=1,sg=14): # soft light added to the picture
    if al<=.01 or w<2:return
    m,p=gmask(max(1,int(w*U/4)),max(1,int(h*U/4)),sg*U/4);m=cv2.resize(m,None,fx=4,fy=4);x=int(x*U)-p*4;y=int(y*U)-p*4
    x0,y0,x1,y1=max(x,0),max(y,0),min(x+m.shape[1],PW),min(y+m.shape[0],PH)
    if x1>x0 and y1>y0:f[y0:y1,x0:x1]+=m[y0-y:y1-y,x0-x:x1-x,None]*np.array(col,np.float32)*al
@functools.lru_cache(60)
def badge_img(sz,clip): # the ball's batting (wicket: bowling) team; without a clip our side
    B_=CFG.get('balls') or [];own=next((q['clip'] for q in B_ if q.get('inn')==CFG.get('bat_innings',1) and q.get('kind')!='wicket'),None) if CFG.get('full_match') else None
    p=os.path.join(DIR,f'badges/{clip}.png' if clip else CFG.get('badge') or f"badges/{own or (B_[0]['clip'] if B_ else next(iter(CFG['clips'])))}.png");im=Image.open(p).convert('RGBA') if os.path.exists(p) else None
    return None if im is None else np.array(im.resize((int(sz*U),)*2,Image.LANCZOS)).astype(np.float32)*np.array([1,1,1,1/255],np.float32)
def badge(f,x,y,sz,al=1,clip=None): # round team badge centred on x,y; True if there is one
    b_=badge_img(sz,clip)
    if b_ is not None:blit(f,b_,x,y,1,al)
    return b_ is not None
def roll(f,a,b_,u,x,y,sz,col,kind,anchor='r',hot=None,skew=0): # number a rolls over to b_ at u=0
    if u<0 or str(a)==str(b_):put(f,str(a),x,y,sz,col,kind,anchor,skew=skew);return
    q=eo(u/.45);c=mixc(hot or col,col,ss((u-.5)/.8));c=tuple(round(v/8)*8 for v in c)
    if q<1:put(f,str(a),x,y-q*sz*.75,sz,col,kind,anchor,(1-q)**2,skew=skew)
    put(f,str(b_),x,y+(1-q)*sz*.75,sz,c,kind,anchor,q,1+.25*math.exp(-u*6),skew=skew)
fade=lambda t,d,a=.3,b_=.22:eo(t/a)*(1-ss((t-d+b_)/b_))
# ---------- facts for the score bar
def facts(q,after,runs=None,u=0): # the ball's optional facts, before or after it was played
    q=q or {};r=q.get('runs') or 0;w=q.get('kind')=='wicket';o={}
    if q.get('faced') is not None:o['faced']=q['faced']+after
    if q.get('score'):
        s,k=map(int,q['score'].split('/'));o['score']=f'{s+r*after}/{k+(w and after)}'
    if q.get('over_balls') is not None:o['dots']=list(q['over_balls'])+(['W' if w else str(r)] if after else [])
    if q.get('need'):
        n,bl=q['need'][0]-r*after,q['need'][1]-after;o['need']=f'NEED {n} OFF {bl}' if n>0 else ''
    if after and u>1.8 and runs is not None and o.get('faced'):o['need']=f"STRIKE RATE {round(100*runs/o['faced'])}" # takes over once the new target has been read
    return o
def dots(f,D_,x,y,s,al=1,new=9.,sq=False,fresh=False): # this over, ball by ball; the last one pops when fresh. Returns the width
    n=max(6,len(D_));st=s*1.22
    for i in range(n):
        v=D_[i] if i<len(D_) else None;k=back(cl((new-.15)/.3)) if fresh and i==len(D_)-1 else 1;z=s*k
        if z<2:continue
        c={'4':TEAMC,'6':ORANGE,'W':RED}.get(v,(74,84,108)) if v is not None else (44,52,74)
        if STY=='neon' and v in('4','6'):c=CYAN if v=='4' else LIME
        if STY=='clean' and v is None:c=(212,217,226)
        if STY=='clean' and v is not None and v not in '46W':c=(120,130,150)
        box(f,x+i*st+s/2-z/2,y-z/2,z,z,c,al,r=6 if sq else z/2)
        if v is not None and k>.5:put(f,'•' if v=='0' else v,x+i*st+s/2,y,s*.62,on(c),'wide',al=al)
    return n*st
def goal(n): # next milestone and how far along
    m=50 if n<50 else 100 if n<100 else 150 if n<150 else 200;return m,cl((n-(m-50))/50)
BW=940 if V else 1040 # score bar width
def bug(before,after,sub,x,y,at,name=None,info=None):
    nm=(name or CFG['player']).upper();batter=before is not None and after is not None;y0=(1360 if V else 846) if STY!='clean' else (1420 if V else 900);x0=70 if V else 90
    def o(f,t,d):
        u=t-at;hit=u>=0;F_=facts(info,int(hit),after if batter else None,u);q=eo(t/.35);n=(after if hit else before) if batter else None;s=sub if isinstance(sub,str) else sub[hit];al=cl((q-.5)/.4)
        s_=' '.join(p.strip() for p in s.split('|')[:1]);extra='' if TEAM else '   '.join(p.strip() for p in s.split('|')[1:]);h=112;w=BW;x=x0
        flash=math.exp(-u*3.5) if hit else 0
        if STY=='night':
            glow(f,x+20,y0+10,w-40,h+40,TEAMC,.35*q+.5*flash,26);box(f,x,y0,w,h+66,INK,.86,20,q,glass=True)
            box(f,x+8,y0-3,(w-16),5,TEAMC,q,2,q,col2=ORANGE)
            bx=x+26
            if al>.02 and badge(f,x+66,y0+58,88,al,(info or {}).get('clip')):bx=x+128
            rw=0
            if batter:
                fc=F_.get('faced');rx=x+w-34
                if fc is not None:put(f,f'({fc})',rx,y0+66,44,GREY,'cond','r',al);rx-=tw(f'({fc})',44)+14
                if al>.4:roll(f,before,after,u,rx,y0+58,96,WHITE,'cond',hot=ORANGE)
                rw=x+w-rx+tw(str(after),96)
            put(f,nm,bx,y0+58,fit(nm,66,x+w-rw-bx-30),WHITE,'cond','l',al)
            box(f,x+22,y0+h-2,w-44,2,(120,135,170),.35*al)
            z=x+30
            if 'dots' in F_:z+=dots(f,F_['dots'],z,y0+h+30,40,al,u,fresh=hit)+16
            R_=F_.get('need') or extra or s_;L_=F_.get('score');L_=(CFG.get('short','')+' '+L_).strip() if L_ else s_
            put(f,R_,x+w-30,y0+h+30,36,ORANGE,'wide','r',al);rm=x+w-60-tw(R_,36,'wide')
            if tw(L_,36,'wide')<rm-z and L_!=R_:put(f,L_,z,y0+h+30,36,WHITE,'wide','l',al)
            if batter: # progress to the next fifty, on the lower edge
                m,p0=goal(before);p1=cl((after-(m-50))/50);p=p0+(p1-p0)*(eo(u/.7) if hit else 0);box(f,x+20,y0+h+61,w-40,5,(60,70,96),.8*al,2)
                if p>0:glow(f,x+20,y0+h+61,(w-40)*p,5,ORANGE,.5*al,6);box(f,x+20,y0+h+61,max(6,(w-40)*p),5,ORANGE,al,2)
        elif STY=='clean':
            h=82;P=(247,248,250);T=(20,28,46);cx=x;box(f,x+3,y0+5,w,h,(0,0,0),.25*q,6,q);box(f,x,y0,w,h,P,.98,6,q);box(f,x,y0,h+8,h,BLUE,1,6,q)
            if al>.02 and not badge(f,x+(h+8)/2,y0+h/2,70,al,(info or {}).get('clip')):put(f,CFG.get('short',nm[:1]),x+(h+8)/2,y0+h/2,40,on(BLUE),'sans',al=al)
            rx=x+w-24;R_=F_.get('score')
            if R_:
                bw=190;box(f,x+w-bw,y0,bw,h,T,.98*al,6);put(f,R_,x+w-bw/2,y0+28,40,WHITE,'sans',al=al);put(f,s_,x+w-bw/2,y0+62,24,GREY,'sans',al=al);rx=x+w-bw-24
            if batter:
                fc=F_.get('faced')
                if fc is not None:put(f,str(fc),rx,y0+h/2+4,30,(110,120,140),'sans','r',al);rx-=tw(str(fc),30,'sans')+12
                if al>.4:roll(f,before,after,u,rx,y0+h/2,58,T,'black',hot=mixc(BLUE,T,0))
                rx-=tw(str(after),58,'black')+20
            put(f,nm,x+h+32,y0+h/2,fit(nm,42,rx-x-h-36,'sans'),T,'sans','l',al)
            box(f,x,y0+h,w*eo((t-.15)/.5),5,ORANGE,q)
            z=x+4;yy=y0-36
            if 'dots' in F_:
                box(f,x,yy-26,330,52,P,.94*al,5);dots(f,F_['dots'],x+14,yy,40,al,u,fresh=hit);z=x+342
            R_=F_.get('need') or extra
            if R_:box(f,z,yy-26,tw(R_,30,'sans')+40,52,T,.94*al,5);put(f,R_,z+20,yy,30,WHITE,'sans','l',al)
        else:
            h=104;g=mixc(PINK,LIME,.5+.5*math.sin(t*5)) if flash>.3 else PINK;sl=26
            glow(f,x+20,y0+10,w-20,h-20,PINK,.30*q+.7*flash,24);box(f,x-5,y0-5,w+10,h+10,g,q,q=q,col2=CYAN,slant=sl+2);box(f,x,y0,w,h,PANEL,.96*q,q=q,slant=sl)
            rx=x+w-16
            if batter:
                fc=F_.get('faced')
                if fc is not None:put(f,f'OFF {fc}',rx,y0+68,36,CYAN,'imp','r',al,skew=.2);rx-=tw(f'OFF {fc}',36,'imp')+22
                if al>.4:roll(f,before,after,u,rx,y0+h/2,86,LIME,'imp',hot=WHITE,skew=.2)
                rx-=tw(str(after),86,'imp')+34
            bx=x+44
            if al>.02 and badge(f,x+78,y0+h/2,92,al,(info or {}).get('clip')):bx=x+138
            put(f,nm,bx,y0+h/2,fit(nm,62,rx-bx-16,'imp'),WHITE,'imp','l',al,skew=.2)
            z=x+4;yy=y0+h+38
            if 'dots' in F_:z+=dots(f,F_['dots'],z,yy,42,al,u,sq=True,fresh=hit)+18
            R_=F_.get('need') or extra or s_;b2=fit(R_,38,x+w-z-40,'imp');box(f,z,yy-26,tw(R_,b2,'imp')+44,52,LIME,al,q=eo((t-.2)/.3),slant=13);put(f,R_,z+24,yy,b2,INK,'imp','l',al*cl((t-.35)/.15),skew=.2)
    return o
# ---------- big moments
def burst(L,y,sz,x0=None,accent=(),pips=0,lit=0):
    s=L if isinstance(L,str) else ''.join(L);X=W/2 if x0 is None else x0;big=len(accent)>=len(s);wk_=s.startswith('WICKET');col=RED if wk_ else ORANGE if big else WHITE
    y=1130 if V else y
    def o(f,t,d):
        out=1-ss((t-d+.22)/.22);q=back(cl(t/.28));al=cl(t/.1)*out
        if STY=='night':
            z=fit(s,sz*(1.25 if big else 1.1),W*.86 if V else 760,'wide');w=tw(s,z,'wide');b_=eo(t/.35)*out;hc=RED if wk_ else ORANGE if big else TEAMC
            f*=1-.30*b_;glow(f,X-w*.55*b_,y-z*.20,w*1.1*b_,z*.4,hc,.75*b_,60);glow(f,X-w*.7*b_,y+z*.52,w*1.4*b_,4,hc,1.3*b_,8);box(f,X-w*.62*b_,y+z*.52,w*1.24*b_,4,WHITE,b_,2)
            put(f,s,X,y,z,WHITE if wk_ else col,'wide',al=al,sc=(1.7-.7*eo(t/.22))*(1+.03*t),shadow=True,sweep=(t-.25)/.55)
            if big:
                for p_ in P[:36]: # slow embers rise
                    e=(t*.9+p_[4])%1;glow(f,X+(p_[0]-.5)*w*1.5,y+z*.5-e*z*(1.0+p_[1]),4,4,hc,(1-e)*1.6*out,4)
        elif STY=='clean': # a flag above the score bar: the picture stays clear
            z=132 if V else 112;w=tw(s,z,'black')+90;hh=z*1.22;x=70 if V else 90;yy=(1180 if V else 675);c=RED if wk_ else ORANGE if big else BLUE
            a=eo(t/.22);b_=eo((t-.07)/.28);e=1-out;box(f,x+w*e,yy,(w+22)*(1-e),hh,INK if c is not BLUE else ORANGE,.98,4,a);box(f,x+w*e,yy,max(1,w*(1-e)),hh,c,1,4,b_)
            if out>.9:put(f,s,x+45,yy+hh/2+(1-eo((t-.12)/.3))*z*.5,z,on(c),'black','l',cl((t-.12)/.2))
        else:
            z=fit(s,sz*(1.5 if big else 1.3),W*.9 if V else 820,'imp');c=RED if wk_ else LIME if big else CYAN;n=0
            f*=1-.35*al
            for k in(-2,-1): # hollow echoes slide out above, clear of the score bar
                e=eo((t-.06*abs(k))/.3);put(f,s,X+math.sin(t*3+k)*22,y+k*z*.62*e,z,c,'imp',al=al*(.75 if abs(k)==1 else .35)*e,skew=.2,stroke=4,scol=(PINK if k%2 else CYAN) if c is LIME else PINK,hollow=True)
            put(f,s,X+(9 if t<.5 else 5),y+(9 if t<.5 else 5),z,PINK,'imp',al=al,sc=2.1-1.1*eo(t/.16),skew=.2);put(f,s,X,y,z,c if int(t*20)%2 or t>.35 else WHITE,'imp',al=al,sc=2.1-1.1*eo(t/.16),skew=.2)
        for k in range(pips):
            e=back((t-.35-k*.07)/.25) if t>.35+k*.07 else 0
            if e>0:box(f,X+(k-(pips-1)/2)*46-16*e,y+sz*.75,32*e,12,ORANGE if k<lit else (100,110,135),out,6)
    return o
def wicket(n,y):return burst('WICKET!',y,250 if V else 230,accent=(6,),pips=TOTALW,lit=n)
def four(y,x=None):return burst('FOUR',y,230 if V else 210,x)
def six(y,x=None):return burst('SIX',y,300 if V else 270,x,accent=(0,1,2))
def milestone(big,line,y,x=None):
    X=W/2 if x is None else x;b_=burst(big,y,420 if V else 360,X,accent=range(len(big)))
    def o(f,t,d):
        b_(f,t,d);q=fade(t-.35,d-.35);z=fit(line,50,W*.8);w=tw(line,z)+80;yy_=(1130 if V else y)+240;X_=X
        if STY=='clean':X_=(70 if V else 90)+w/2;yy_=(1180 if V else 675)+(132 if V else 112)*1.22+10
        box(f,X_-w/2,yy_,w,80,INK if STY!='neon' else LIME,.9*q,8,eo((t-.35)/.3));put(f,line,X_,yy_+40,z,WHITE if STY!='neon' else INK,al=q)
    return o
def card(name,how,score,y,x0=None): # the out batter
    def o(f,t,d):
        q=fade(t,d);w=BW if V else 900;x=70 if V else 90;h=128;yy=1350 if V else 800;al=cl((q-.5)/.4);K_={'night':'cond','clean':'sans','neon':'imp'}[STY];sk=.2 if STY=='neon' else 0
        if STY=='night':glow(f,x+20,yy+10,w-40,h+40,RED,.5*q,26);box(f,x,yy,w,h+68,INK,.78,20,q,glass=True);box(f,x+8,yy-3,w-16,5,RED,q,2,q)
        elif STY=='clean':box(f,x,yy,w,h+62,(247,248,250),.98,6,q);box(f,x,yy,12,h+62,RED,1,0,q)
        else:box(f,x-5,yy-5,w+10,h+72,RED,q,q=q,col2=PINK,slant=34);box(f,x,yy,w,h+62,PANEL,.96,q=q,slant=32)
        T=(20,28,46) if STY=='clean' else WHITE;put(f,score,x+w-34,yy+66,fit(score,82,w*.4,K_),RED if STY=='clean' else ORANGE if STY=='night' else LIME,K_,'r',al,skew=sk);r_=tw(score,fit(score,82,w*.4,K_),K_)
        put(f,name,x+38,yy+66,fit(name,76 if STY!='clean' else 56,w-r_-110,K_),T,K_,'l',al,skew=sk);put(f,how,x+38,yy+h+24,fit(how,36,w-80,K_),GREY if STY!='clean' else (95,105,125),K_,'l',al*cl((t-.2)/.2),skew=sk)
    return o
def tag(s,x,y,sz=44,col=ORANGE,tc=NAVY):
    def o(f,t,d):
        q=fade(t,d,b_=.2);z=sz*.9;al=cl((q-.5)/.4);K_={'night':'wide','clean':'sans','neon':'imp'}[STY];w=tw(s,z,K_)+z*1.3;h=z*1.6
        if STY=='night':box(f,x,y,w,h,INK,.74,h/2,q,glass=True);box(f,x+z*.45,y+h/2-z*.14,z*.28,z*.28,ORANGE,al,z*.14);put(f,s,x+z*.95,y+h/2,fit(s,z*.86,w-z*1.4,K_),WHITE,K_,'l',al)
        elif STY=='clean':box(f,x,y,w,h,(247,248,250),.97,5,q);box(f,x,y,8,h,ORANGE,1,0,q);put(f,s,x+w/2+4,y+h/2,z*.9,(20,28,46),K_,al=al)
        else:box(f,x,y,w,h,CYAN,q,q=q,slant=h*.25);put(f,s,x+w/2+h*.12,y+h/2,z,INK,K_,al=al,skew=.2)
    return o
def replay(x,y):
    y=1440 if V else 900
    def o(f,t,d):
        q=eo(t/.3)
        if STY=='clean':tag('REPLAY',x,y,40)(f,t,d);return
        b_=int(H*.045*q);c=TEAMC if STY=='night' else PINK
        for a in(0,H-b_):f[int(a*U):int((a+b_)*U)]*=.12
        box(f,0,b_-3,W,3,c,q,q=q,col2=ORANGE if STY=='night' else CYAN);box(f,0,H-b_,W,3,c,q,q=q,col2=ORANGE if STY=='night' else CYAN)
        tag('SLOW-MO REPLAY',x,y,40)(f,t,d);z=t/d*(W-2*x);box(f,x,y+84,W-2*x,4,(120,130,150),.5*q,2);box(f,x,y+84,max(4,z),4,ORANGE if STY=='night' else LIME,q,2) # how far the replay is
    return o
def slam(s,y,sz,col=WHITE,delay=0,x=None):
    def o(f,t,d):
        q=(t-delay)/.18
        if q<=0:return
        X=x or W/2;al=cl(q*2)*(1-ss((t-d+.12)/.12));K_={'night':'wide','clean':'black','neon':'imp'}[STY];z=fit(s,sz*(1.1 if STY!='clean' else .72),W*.88 if V else 860,K_)
        if STY=='night':w=tw(s,z,K_);glow(f,X-w/2,y-z*.15,w,z*.3,TEAMC,.8*al,50);put(f,s,X,y,z,col,K_,al=al,sc=1.5-.5*eo(q),shadow=True,sweep=(t-delay-.1)/.4)
        elif STY=='clean':
            w=tw(s,z,K_)+70;c=ORANGE if tuple(col)==ORANGE else BLUE;box(f,X-w/2,y-z*.62,w,z*1.24,c,al,5,eo(q));put(f,s,X,y,z,on(c),K_,al=al*cl(q-.4))
        else:
            for k in(1,-1):put(f,s,X,y+k*z*.75*eo(q-.3),z,PINK,K_,al=al*.8,skew=.2,stroke=4,scol=PINK if k>0 else CYAN,hollow=True)
            put(f,s,X,y,z,LIME if tuple(col)==ORANGE else WHITE,K_,al=al,sc=1.9-.9*eo(q),skew=.2,shadow=True)
    return o
def player(px,py,r): # spotlight and name over the frozen picture
    m=np.exp(-((np.hypot(xx-px,(yy-py)*.62)/r)**4))[...,None].astype(np.float32)
    def o(f,t,d):
        q=eo(t/.18)*(1-ss((t-d+.15)/.15));k=.72 if STY!='clean' else .55;g=f.mean(2,keepdims=True)
        f[:]=(f*m+(g*(1-k) if STY!='neon' else g/255*np.array(GLOW,np.float32)*.8)*(1-m))*q+f*(1-q)
        w=860 if V else 900;x=W/2-w/2 if V else 90;yy_=H*.70 if V else H*.76;al=cl((q-.5)/.4);n=CFG['player'];K_={'night':'wide','clean':'black','neon':'imp'}[STY];c={'night':TEAMC,'clean':BLUE,'neon':LIME}[STY]
        lay=np.zeros((H,W,3),np.uint8);cv2.ellipse(lay,(int(px),int(py+r*1.12)),(int(r*.85*q),int(r*.2*q)),0,0,360*q,tuple(int(v) for v in(c if STY!='clean' else ORANGE)),6,cv2.LINE_AA);lay=lay if U==1 else cv2.resize(lay,(PW,PH));f+=lay
        if STY=='night':glow(f,x+20,yy_+20,w-40,130,TEAMC,.5*q,30);box(f,x,yy_,w,184,INK,.72,22,q,glass=True);box(f,x+8,yy_-3,w-16,5,TEAMC,q,2,q,col2=ORANGE);T=WHITE
        elif STY=='clean':box(f,x,yy_,w,176,(247,248,250),.98,6,q);box(f,x,yy_,14,176,BLUE,1,0,q);T=(20,28,46)
        else:box(f,x-6,yy_-6,w+12,188,PINK,q,q=q,col2=CYAN,slant=46);box(f,x,yy_,w,176,PANEL,.96,q=q,slant=44);T=WHITE
        bx=x+46+(24 if STY=='neon' else 0)
        if badge(f,x+100+16*(STY=='neon'),yy_+88,130,al):bx=x+188+20*(STY=='neon')
        put(f,n,bx,yy_+72,fit(n,92,w-(bx-x)-40,K_),T,K_,'l',al,skew=.2*(STY=='neon'));put(f,CFG['role'],bx,yy_+138,38,{'night':ORANGE,'clean':(95,105,125),'neon':CYAN}[STY],K_ if STY!='clean' else 'sans','l',al,skew=.2*(STY=='neon'))
    return o
# ---------- full-screen cards
def backdrop(f,t): # darkened, tinted picture behind titles and cards
    q=eo(t/.3)
    if STY=='night':
        f*=1-.78*q;f+=np.array(INK,np.float32)*.6*q
        for k in range(3):glow(f,W*(.15+.35*k)+math.sin(t*.7+k*2)*90,-60,40,H*.55,mixc(TEAMC,WHITE,.2),.20*q,120)
        glow(f,W*.1,H-10,W*.8,10,TEAMC,.8*q,90)
    elif STY=='clean':
        g=f.mean(2,keepdims=True);f[:]=f*(1-q)+(g*.18+np.array(mixc(INK,BLUE,.16),np.float32)*.95)*q;box(f,0,0,18 if V else 24,H*q,BLUE,1);box(f,18 if V else 24,0,6,H*q,ORANGE,1)
    else:
        g=f.mean(2,keepdims=True)/255;f[:]=f*(1-q)+(g*np.array(GLOW,np.float32)+np.array(DEEP,np.float32))*q
        for k in range(6):box(f,((k*.31+t*.22)%1.5-.3)*W,H*((.03,.07,.11,.89,.93,.97) if V else (.012,.03,.05,.06,.978,.988))[k],W*.34,10,[LIME,CYAN,PINK][k%3],.75*q,slant=5)
def title(lines):
    def o(f,t,d):
        backdrop(f,t);K_={'night':'wide','clean':'black','neon':'imp'}[STY]
        for i,(s,y,sz,c,dl) in enumerate(lines):
            q=(t-dl)/.3
            if q<=0:continue
            hero=sz>150;c2=c if STY!='neon' else {0:CYAN}.get(i,LIME if tuple(c)==ORANGE else WHITE)
            z=fit(s,sz*(1 if hero else .9),W*(.86 if hero else .84),K_ if hero else 'sans' if STY=='clean' else K_);k=K_ if hero else 'sans' if STY=='clean' else K_;al=cl(q*1.5);e=eo(q);sk=.2*(STY=='neon')
            if STY=='clean':put(f,s,W*.09,H*y+(1-e)*50,z,c2,k,'l',al)
            elif hero and STY=='neon':
                for j in((-1,1) if V else (-1,)):put(f,s,W/2+j*14,H*y+j*z*.78*e,z,PINK,k,al=al*.6,skew=sk,stroke=4,scol=[PINK,CYAN][j>0],hollow=True)
                put(f,s,W/2+7,H*y+7,z,PINK,k,al=al,skew=sk);put(f,s,W/2,H*y,z,c2,k,al=al,sc=1.6-.6*e,skew=sk)
            else:
                put(f,s,W/2,H*y+(0 if hero else (1-e)*40),z,c2,k,al=al,sc=1.35-.35*e if hero else 1,skew=sk,shadow=hero,sweep=(t-dl-.3)/.7 if hero else None)
                if hero:w=tw(s,z,k)*eo((t-dl-.15)/.5);glow(f,W/2-w/2,H*y+z*.62,w,4,TEAMC,1.2,8);box(f,W/2-w/2,H*y+z*.62,w,4,WHITE,1,2)
    return o
def endcard(f,t,d):
    backdrop(f,t);K_={'night':'wide','clean':'black','neon':'imp'}[STY];K2='sans' if STY=='clean' else K_;sk=.2*(STY=='neon');left=STY=='clean';ax='l' if left else 'c';cx=W*.09 if left else W/2
    acc={'night':ORANGE,'clean':ORANGE,'neon':LIME}[STY]
    def ln(s,y,sz,col,dl,k=K2,w=.84):
        q=(t-dl)/.3
        if q>0:put(f,s,cx,H*y+(1-eo(q))*36,fit(s,sz,W*w,k),col,k,ax,cl(q*1.5),skew=sk)
    if not left and badge(f,W/2,H*(.13 if V else .09),(190 if V else 130),eo(t/.4)):pass
    elif left:badge(f,W*.86,H*(.13 if V else .15),(190 if V else 160),eo(t/.4))
    ln(CFG['player'],.225 if V else .20,96 if V else 80,WHITE,.1,K_,.7 if left else .84)
    fg=CFG['figures'];q=(t-.25)/.35;z=fit(fg,340 if V else 270,W*.8,K_);yf=.345 if V else .37
    if q>0:
        n=int(fg) if fg.isdigit() else None;s=str(int(n*eo((t-.25)/.9))) if n else fg # a plain score counts up
        if STY=='night':glow(f,W/2-200,H*yf-30,400,60,TEAMC,.9*eo(q),80)
        if STY=='neon':put(f,s,cx+10,H*yf+10,z,PINK,K_,ax,cl(q*2),skew=sk)
        put(f,s,cx,H*yf,z,acc,K_,ax,cl(q*2),1.3-.3*eo(q) if not left else 1,skew=sk,sweep=(t-1.2)/.6 if STY=='night' else None)
    ln(CFG['figures_line'],.455 if V else .53,46,WHITE,.5)
    R=CFG['rows'];text_rows=any(len(str(s))>7 for _,_,s in R) or len(R)>3 # three short numbers: tiles; names or long values: rows
    w=W*.82 if V else W*(.62 if not left else .66);x0=W*.09 if left or V else W/2-w/2;y0=H*(.51 if V else .60)
    for i,(a,b_,s) in enumerate(R):
        e=eo((t-.7-i*.13)/.35)
        if e<=0:continue
        if text_rows:hh=(300 if V else 250)/max(3,len(R));x,y,ww,hh=x0,y0+i*(hh+10),w,hh
        else:ww=(w-2*18)/3;x,y,hh=x0+i*(ww+18),y0+(1-e)*60,(250 if V else 210)
        if STY=='night':box(f,x,y,ww,hh,(28,36,62),.85*e,18);box(f,x+14,y-2,ww-28,4,TEAMC,e,2,col2=ORANGE)
        elif STY=='clean':box(f,x,y,ww,hh,(247,248,250),.98*e,6);box(f,x,y+hh-7,ww,7,ORANGE if i%2 else BLUE,e)
        else:box(f,x-4,y-4,ww+8,hh+8,[PINK,CYAN,LIME][i%3],e,14);box(f,x,y,ww,hh,PANEL,e,12)
        T=(20,28,46) if STY=='clean' else WHITE;T2=(95,105,125) if STY=='clean' else GREY
        if text_rows:put(f,str(a),x+26,y+hh/2,fit(str(a),hh*.52,ww*.5,K2),T,K2,'l',e,skew=sk);put(f,str(b_),x+ww*.66,y+hh/2,fit(str(b_),hh*.38,ww*.26,K2),T2,K2,al=e,skew=sk);put(f,str(s),x+ww-24,y+hh/2,fit(str(s),hh*.56,ww*.2,K_),acc if STY!='clean' else BLUE,K_,'r',e,skew=sk)
        else:put(f,str(a),x+ww/2,y+hh*.18,fit(str(a),34,ww*.86,K2),T2,K2,al=e,skew=sk);put(f,str(s),x+ww/2,y+hh*.51,fit(str(s),100,ww*.8,K_),T if STY!='neon' else [PINK,CYAN,LIME][i%3],K_,al=e,skew=sk);put(f,str(b_),x+ww/2,y+hh*.83,fit(str(b_),30,ww*.86,K2),T2,K2,al=e,skew=sk)
    ln(CFG['result'],.70 if V else .855,44,acc,1.3);ln(CFG['scores'],.735 if V else .905,38,WHITE,1.45);ln(CFG['credit'],.775 if V else .955,27,GREY,1.6)
def wipe(f,p): # p -1..1, covers fully at 0
    br=CFG.get('brand','');K_={'night':'wide','clean':'black','neon':'imp'}[STY]
    cs={'night':[mixc(TEAMC,INK,.2),INK],'clean':[ORANGE,BLUE],'neon':[LIME,PINK,PANEL]}[STY];n=len(cs)
    for k,c in enumerate(cs):
        w=W*1.5;x=-W*.25+p*(1+.18*(k if p<0 else n-1-k))*W*1.75
        if STY=='clean':box(f,x-W*.1,0,w*1.1,H,c)
        else:para(f,x-H*.09,0,w,H,c,1)
        if STY=='night' and k==1:
            for e in(x-H*.09,x-H*.09+w):glow(f,e+H*.045,0,10,H,TEAMC,.9,24)
    if br:put(f,br,W/2+p*W*1.75,H/2,fit(br,150,W*.8,K_),on(cs[-1]) if STY!='neon' else LIME,K_,skew=.2*(STY=='neon'))
# ---------- full match (fullmatch.py)
def style_board(head,lines,sub=None,chips=None): # head, then lines (text, size, colour); chips: rows of (label, 'WLWLL')
    KH={'night':'wide','clean':'black','neon':'imp'}[STY];K_={'night':'cond','clean':'sans','neon':'imp'}[STY];sk=.2*(STY=='neon');acc=LIME if STY=='neon' else ORANGE
    def o(f,t,d):
        q=eo(t/.35)*(1-ss((t-d+.3)/.3));backdrop(f,t);w=W*.76;x=W/2-w/2;y0=H*.12
        if STY=='night':box(f,x,y0,w,H*.76,INK,.55*q,26,glass=True);glow(f,x+20,y0,w-40,4,TEAMC,.9*q,16);box(f,x+14,y0-3,w-28,5,TEAMC,q,2,q,col2=ORANGE)
        elif STY=='neon':box(f,x-6,y0+52,w+12,H*.72,PINK,.9*q,16,col2=CYAN);box(f,x,y0+58,w,H*.72-12,PANEL,.96*q,12)
        a=eo((t-.12)/.3)
        if STY=='neon':
            z=fit(head,84,w*.8,KH);ww=tw(head,z,KH)+90;box(f,W/2-ww/2-14,y0,ww,112,LIME,1,q=q,slant=28);put(f,head,W/2,y0+56,z,INK,KH,al=a,skew=sk)
        elif STY=='clean':z=fit(head,78,w,KH);put(f,head,x,y0+50,z,WHITE,KH,'l',a);box(f,x,y0+108,170,8,ORANGE,1,0,q)
        else:put(f,head,W/2,y0+66,fit(head,78,w*.9,KH),WHITE,KH,al=a,sweep=(t-.4)/.7);box(f,x+w*.3,y0+122,w*.4,3,TEAMC,q,1,q)
        left=STY=='clean'
        if sub:put(f,sub,x if left else W/2,y0+158,fit(sub,34,w*.9,K_),GREY,K_,'l' if left else 'c',a,skew=sk)
        y=y0+(205 if sub else 165);n=sum(int(v[1]*1.3)*1.18 for v in lines);k=min(1.4,(H*.84-y)/max(1,n));y+=0 if chips else max(0,(H*.84-y-n*k)*.45) # fill the panel
        for i,(s_,sz,col) in enumerate(lines):
            sz=int(sz*1.3*k);a=eo((t-.35-i*.09)/.3);c=tuple(col)
            if a>0:c=acc if c[0]>200 and 80<c[1]<215 and c[2]<110 else c;put(f,s_,x if left else W/2-(1-a)*60,y+sz*.55+(1-a)*20*left,fit(s_,sz,w*.93,K_),c,K_,'l' if left else 'c',a,skew=sk)
            y+=sz*1.18
        for j,(lab,res) in enumerate(chips or []):
            yy_=y+90+j*190;a=eo((t-.5-j*.2)/.3);cx=x+w-6*98
            put(f,lab,x+(0 if left else 34),yy_+42,fit(lab,54,w-6*98-60,K_),WHITE,K_,'l',a,skew=sk)
            for i,r in enumerate(res):
                b_=back((t-.7-j*.2-i*.08)/.25) if t>.7+j*.2+i*.08 else 0
                if b_>0:box(f,cx+i*98+42-42*b_,yy_+42-42*b_,84*b_,84*b_,(34,176,92) if r=='W' else RED,1,42 if STY=='night' else 10);put(f,r,cx+i*98+42,yy_+42,50,WHITE,KH,al=cl(b_))
    return o
def style_xi(f,t,d): # both playing XIs side by side
    q=eo(t/.35);backdrop(f,t);KH={'night':'wide','clean':'black','neon':'imp'}[STY];K_={'night':'cond','clean':'sans','neon':'imp'}[STY];sk=.2*(STY=='neon')
    for side,(team,names) in enumerate(INFO['xi']):
        x=W*(.07+.47*side);w=W*.40;y=H*.08;c=[LIME,CYAN][side] if STY=='neon' else [BLUE,ORANGE][side];h=H*.84
        if STY=='night':box(f,x,y,w,h,INK,.6*q,22,glass=True);glow(f,x+20,y,w-40,4,c,.8*q,14)
        elif STY=='neon':box(f,x-5,y-5,w+10,h+10,[PINK,CYAN][side],q,14);box(f,x,y,w,h,PANEL,.97*q,12)
        else:box(f,x,y,w,h,(247,248,250),.97*q,8)
        box(f,x,y,w,100,c,q,{'night':22,'clean':8,'neon':12}[STY],q);put(f,team,x+w/2,y+50,fit(team,58,w*.9,KH),on(c),KH,al=cl((q-.6)/.4),skew=sk)
        for i,n in enumerate(names):
            a=eo((t-.3-i*.05-side*.15)/.3);st=(h-130)/max(11,len(names));T=(20,28,46) if STY=='clean' else WHITE
            put(f,str(i+1),x+58+(1-a)*40,y+125+st*(i+.4),30,c if STY!='clean' else (120,130,150),K_,'r',a,skew=sk);put(f,n,x+84+(1-a)*40,y+125+st*(i+.4),fit(n,42,w-120,K_),T,K_,'l',a,skew=sk)
