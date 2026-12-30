# Ready-made batting edit, run by render.py when match.json has "balls". Every length is in beats of the music, impacts land on a beat.
# ball: clip, over, before, after, runs, hit (bat on ball, second in the clip), x, y (batter's waist, source pixels); optional umpire [x,y] for a six,
#       spot (beats before the hit to freeze for the spotlight; default 4: the bowler must not hide the batter).
# match.json also needs: "headline" (VINAY), "subline" (22 (28)  |  5 FOURS), "teams", "event", "cold" (three short texts, matched to first/last/best ball).
# Without timeline.py the edit is auto(). For extra moments (a catch, wickets) write a timeline.py that calls these helpers and shot().
# Team reel ("team_reel": true): balls from `score.py pick`, boundaries of any batter (who, team score) and wickets (kind "wicket",
#       who = bowler, card = [out batter, how, score] from the scorecard; hit, x, y = the moment of the dismissal and where it happens).
BT=60/CFG['music']['bpm'];D={};_a=_b=0;TEAM=bool(CFG.get('team_reel'))
for q in CFG['balls']:
    if 'hit' not in q:sys.exit(f"{q['clip']}: fill in hit, x, y in match.json (see prep.py shots)")
    r=q.get('runs',0);_a+=r==4;_b+=r==6;D[q['clip']]=(q['over'],q['hit'],q['x'],q['y'],q.get('before'),q.get('after'),r,_a,_b)
BALL={q['clip']:q for q in CFG['balls']}
# Sounds (match.json "sound": {"crowd": true, "commentary": {"gain": 1.7}}): crowd from sfx/ (get_music.py), commentary from vo/<key>.wav (commentary.py)
SND=CFG.get('sound') or {};AUDIO_EXTRA=[];_talk=[-9.];_cn=[0];SFXD=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','sfx')
def say(key,at): # one commentary line at second `at` of the video; the music dips under it
    c=SND.get('commentary');f=f'{DIR}/vo/{key}.wav'
    if c in(None,False) or not os.path.exists(f):return
    with wave.open(f) as w_:n=w_.getnframes()/w_.getframerate()
    t=max(at,_talk[0]+.15) # nobody talks over the line before; a replay line that would come too late is left out
    if key.endswith('_r') and t-at>1.6:return
    AUDIO_EXTRA.append((f,t,c.get('gain',1.7),.75));_talk[0]=t+n
def crowd(kind,at,g=.45): # kind four, six, wicket or win; takes turns between the files of that kind
    L=sorted(n for n in os.listdir(SFXD) if n.startswith(kind+'_') and n.endswith('.mp3')) if SND.get('crowd') and os.path.isdir(SFXD) else []
    if L:_cn[0]+=1;AUDIO_EXTRA.append((os.path.join(SFXD,L[_cn[0]%len(L)]),at,g,0))
def fx(k,h): # sounds for the live moment k whose impact is at second h: louder for sixes and for wickets we take
    q=BALL[k];w=q.get('kind')=='wicket';six_=D[k][6]==6;loud=six_ or (w and not(TEAM and q.get('inn')==CFG.get('bat_innings',1)))
    crowd('wicket' if w else 'six' if six_ else 'four',h+.15,.55 if loud else .35);say(k,h+.7)
def sub(k):
    if TEAM:s=f"OVER {D[k][0]}"+(f"   |   {BALL[k]['team']}" if BALL[k].get('team') else '');return s,s
    f=lambda a,b:'   |   '*(a+b>0)+'   '.join([f'{a} x 4s']*(a>0)+[f'{b} x 6s']*(b>0))
    o,_,_,_,_,_,r,a,b=D[k];return f'OVER {o}'+f(a-(r==4),b-(r==6)),f'OVER {o}'+f(a,b)
def cams(k,pre,post):
    _,c,x,y=D[k][:4];near=y>350 # near: the batter stands at the camera's end and is bigger
    if V:return [(c-pre,x+25,465,523),(c-.1,x,475 if near else 370,500 if near else 420),(c+post,x,460 if near else 360,490 if near else 400)]
    return [(c-pre,960,465,1650),(c-1,x-80,440,1500),(c-.05,x-140,430 if near else 310,1130 if near else 1000),(c+post,x-140,420 if near else 300,1040 if near else 940)]
def word(k):return (six if D[k][6]==6 else four)(1270 if V else 520,None if V else 470)
def bg(k,at):return bug(D[k][4],D[k][5],sub(k),*((60,1420) if V else (90,850)),at,BALL[k].get('who') if TEAM else None,BALL[k])
def b(k,pre,post,extra=(),punch=.8): # live ball
    c=D[k][1];pre*=BT;post*=BT;fx(k,now+pre);shot(k,c-pre,c+post,cams(k,pre,post)[:-1 if extra else 9]+list(extra),hit=[pre],punch=punch,ov=[(word(k),pre,1.6),(bg(k,pre),0,99)])
def rep(k,n,a=.5,z=.8): # slow-motion replay
    _,c,x,y=D[k][:4];near=y>350;w=(430 if near else 320) if V else (760 if near else 640)
    say(k+'_r',now+.3) # the expert on the replay
    shot(k,c-a,c+z,[(c-a,x,y+20,w+40),(c+z,x,y,w)],speed=(a+z)/(n*BT),gain=0,ov=[(replay(60 if V else 90,1560 if V else 910),0,99)])
def spot(k,pre,post,n=4): # stop n beats before the shot, 4-beat spotlight, play on
    c,x,y=D[k][1:4];feet=0 if y>350 else 115 if V else 58;pre*=BT;post*=BT;cam=cams(k,pre+n*BT,post);f0=c-n*BT
    shot(k,f0-pre,f0,cam,ov=[(bg(k,99),.25,99)])
    q=kf(cam,f0);sc=W/q[2];hh=q[2]*H/W;cy=cl(q[1],hh/2,934-hh/2);cx=cl(q[0],q[2]/2,1920-q[2]/2)
    shot(k,f0,f0,cam,freeze=4*BT,trans=False,hit=[0],gain=0,punch=.7,ov=[(player((x-cx)*sc+W/2,(y-cy)*sc+H/2-feet,340 if V else 220),0,4*BT)])
    fx(k,now+n*BT);shot(k,f0,c+post,cam,trans=False,hit=[n*BT],ov=[(word(k),n*BT,1.6),(bg(k,n*BT),0,99)])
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
WK=lambda k:BALL[k].get('kind')=='wicket'
def wk(k,pre,post,punch=1): # a wicket: WICKET! on the dismissal, then the out batter's card
    c=D[k][1];q=BALL[k];pre*=BT;post*=BT;crd=q.get('card') or [q.get('out','WICKET'),f"BOWLED BY {q.get('who','')}".strip(),q.get('team','')]
    ov=[(burst('WICKET!',1400 if V else 780,250 if V else 230,accent=(6,)),pre,1.7),(tag(f"OVER {q['over']}"+(f"   |   {q['team']}" if q.get('team') else ''),60 if V else 90,1480 if V else 910,56 if V else 50),.25,pre-.35)]
    if post>5*BT:ov.append((card(*[str(z).upper() for z in crd],1370 if V else 790),pre+4*BT,post-4*BT-.1))
    fx(k,now+pre);shot(k,c-pre,c+post,cams(k,pre,post),hit=[pre],punch=punch,ov=ov)
def auto_team(): # whole-team reel: every picked moment in match order; replays for wickets, sixes, the first and the last
    K=list(D);n=len(K);best=next((k for k in reversed(K) if D[k][6]==6),None) or next((k for k in reversed(K) if WK(k)),K[-1]);col=(WHITE,WHITE,ORANGE)
    cold([(k,t,c) for k,t,c in zip((K[0],K[n//2] if best in(K[0],K[-1]) else best,K[-1]),CFG['cold'],col)])
    opening(best,6 if V else 8)
    for i,k in enumerate(K):
        full=n<=(6 if V else 10) or WK(k) or D[k][6]==6 or i in(0,n-1)
        if WK(k):wk(k,3 if V else 4,(9 if V else 11) if full else 7)
        else:
            u=ump(k) if D[k][6]==6 and BALL[k].get('umpire') else ()
            b(k,3 if V else 4,(round(6.7/BT) if u else 4) if V else (round(6.7/BT) if u else 6),u,1 if full else .6)
        if full:rep(k,5 if V else 8)
    ending(K[-1],12 if V else 14)
