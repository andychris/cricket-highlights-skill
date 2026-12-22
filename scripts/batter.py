# Ready-made batting edit, run by render.py when match.json has "balls". Every length is in beats of the music, impacts land on a beat.
# ball: clip, over, before, after, runs, hit (bat on ball, second in the clip), x, y (batter's waist, source pixels); optional umpire [x,y] for a six,
#       spot (beats before the hit to freeze for the spotlight; default 4: the bowler must not hide the batter).
# match.json also needs: "headline" (VINAY), "subline" (22 (28)  |  5 FOURS), "teams", "event", "cold" (three short texts, matched to first/last/best ball).
# Without timeline.py the edit is auto(). For extra moments (a catch, wickets) write a timeline.py that calls these helpers and shot().
BT=60/CFG['music']['bpm'];D={};_a=_b=0
for q in CFG['balls']:
    if 'hit' not in q:sys.exit(f"{q['clip']}: fill in hit, x, y in match.json (see prep.py shots)")
    _a+=q['runs']==4;_b+=q['runs']==6;D[q['clip']]=(q['over'],q['hit'],q['x'],q['y'],q['before'],q['after'],q['runs'],_a,_b)
BALL={q['clip']:q for q in CFG['balls']}
def sub(k):
    f=lambda a,b:'   |   '*(a+b>0)+'   '.join([f'{a} x 4s']*(a>0)+[f'{b} x 6s']*(b>0))
    o,_,_,_,_,_,r,a,b=D[k];return f'OVER {o}'+f(a-(r==4),b-(r==6)),f'OVER {o}'+f(a,b)
def cams(k,pre,post):
    _,c,x,y=D[k][:4];near=y>350 # near: the batter stands at the camera's end and is bigger
    if V:return [(c-pre,x+25,465,523),(c-.1,x,475 if near else 370,500 if near else 420),(c+post,x,460 if near else 360,490 if near else 400)]
    return [(c-pre,960,465,1650),(c-1,x-80,440,1500),(c-.05,x-140,430 if near else 310,1130 if near else 1000),(c+post,x-140,420 if near else 300,1040 if near else 940)]
def word(k):return (six if D[k][6]==6 else four)(1270 if V else 520,None if V else 470)
def bg(k,at):return bug(D[k][4],D[k][5],sub(k),*((60,1420) if V else (90,850)),at)
def b(k,pre,post,extra=(),punch=.8): # live ball
    c=D[k][1];pre*=BT;post*=BT;shot(k,c-pre,c+post,cams(k,pre,post)[:-1 if extra else 9]+list(extra),hit=[pre],punch=punch,ov=[(word(k),pre,1.6),(bg(k,pre),0,99)])
def rep(k,n,a=.5,z=.8): # slow-motion replay
    _,c,x,y=D[k][:4];near=y>350;w=(430 if near else 320) if V else (760 if near else 640)
    shot(k,c-a,c+z,[(c-a,x,y+20,w+40),(c+z,x,y,w)],speed=(a+z)/(n*BT),gain=0,ov=[(replay(60 if V else 90,1560 if V else 910),0,99)])
def spot(k,pre,post,n=4): # stop n beats before the shot, 4-beat spotlight, play on
    c,x,y=D[k][1:4];feet=0 if y>350 else 115 if V else 58;pre*=BT;post*=BT;cam=cams(k,pre+n*BT,post);f0=c-n*BT
    shot(k,f0-pre,f0,cam,ov=[(bg(k,99),.25,99)])
    q=kf(cam,f0);sc=W/q[2];hh=q[2]*H/W;cy=cl(q[1],hh/2,934-hh/2);cx=cl(q[0],q[2]/2,1920-q[2]/2)
    shot(k,f0,f0,cam,freeze=4*BT,trans=False,hit=[0],gain=0,punch=.7,ov=[(player((x-cx)*sc+W/2,(y-cy)*sc+H/2-feet,340 if V else 220),0,4*BT)])
    shot(k,f0,c+post,cam,trans=False,hit=[n*BT],ov=[(word(k),n*BT,1.6),(bg(k,n*BT),0,99)])
def ump(k): # camera moves that end on the umpire's signal, about 5 s after a six
    c,(u,v)=D[k][1],BALL[k]['umpire'];x=D[k][2]
    return [(c+2.6,x+25,400,440),(c+3.8,u,v,500),(c+6.8,u+5,v,480)] if V else [(c+2.8,x-115,350,1050),(c+4.4,u-220,v-10,1050),(c+7,u-210,v-10,960)]
def cold(L): # (clip, text, colour), 2 beats each; the words must match the picture
    for k,t,col in L:
        _,c,x,y=D[k][:4];shot(k,c-.25,c+2*BT-.25,[(0,x if V else x-150,(475 if y>350 else 360) if V else y+60,(490 if y>350 else 420) if V else 1000)],ov=[(slam(t,1400 if V else 560,170,col,x=None if V else 500),.05,.85)],hit=[0],trans=False,gain=.6,punch=.8)
def opening(k,n):
    c,x=D[k][1:3];d=n*BT;shot(k,c+1.2,c+3.4,[(0,x if V else x-100,400,480 if V else 1000)],speed=2.2/d,blur=14,trans=False,hit=[0],gain=0,ov=[(title([(CFG['teams'],.33 if V else .2,56,(170,195,255),.1),(CFG['headline'],.43 if V else .42,240 if V else 290,WHITE,.05),(CFG['subline'],.54 if V else .65,120,ORANGE,.3),(CFG['event'],.62 if V else .8,48,WHITE,.5)]),0,d)])
def ending(k,n):
    c,x=D[k][1:3];d=n*BT;shot(k,c+1.5,c+3.7,[(0,x if V else x-100,400,480 if V else 1000)],speed=2.2/d,blur=16,gain=0,hit=[0],ov=[(endcard,0,d)])
def auto():
    K=list(D);best=max(K,key=lambda k:(D[k][6],D[k][1]*0+K.index(k)));n=len(K);col=(WHITE,WHITE,ORANGE)
    cold([(k,t,c) for k,t,c in zip((K[0],K[-1],best if best not in(K[0],K[-1]) else K[n//2]),CFG['cold'],col)])
    opening(best,6 if V else 8)
    room=8 if V else 10 # replays: every ball in a short innings, then only sixes, the first and the last
    for i,k in enumerate(K):
        r=D[k][6]==6;u=ump(k) if r and BALL[k].get('umpire') else ();full=n<=room or r or i in(0,n-1)
        if i==0:spot(k,3,4 if V else 5,BALL[k].get('spot',4))
        else:b(k,3 if V else 4 if full else 3,(round(6.7/BT) if u else 4 if full else 3) if V else (round(6.7/BT) if u else 6 if full else 4),u,1 if r or i==n-1 else .8 if full else .5)
        if full:rep(k,6 if V else 8)
    ending(K[-1],12 if V else 14)
