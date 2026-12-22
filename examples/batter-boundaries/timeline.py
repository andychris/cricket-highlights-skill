# Batter highlights to a licensed track: every length is a whole number of beats (BT), impacts land on a beat.
# D: clip -> (over, bat on ball, batter x, batter y, score before, after, runs, 4s so far, 6s so far)
BT=60/CFG['music']['bpm']
def sub(k):
    f=lambda a,b:'   |   '*(a+b>0)+'   '.join([f'{a} x 4s']*(a>0)+[f'{b} x 6s']*(b>0))
    o,_,_,_,_,_,r,a,b=D[k];return f'OVER {o}'+f(a-(r==4),b-(r==6)),f'OVER {o}'+f(a,b)
def cams(k,pre,post):
    _,c,x,y=D[k][:4];near=y>350 # near: the batter stands at the camera's end and is bigger
    if V:return [(c-pre,x+25,465,523),(c-.1,x,475 if near else 370,500 if near else 420),(c+post,x,460 if near else 360,490 if near else 400)]
    return [(c-pre,960,465,1650),(c-1,x-80,440,1500),(c-.05,x-140,430 if near else 310,1130 if near else 1000),(c+post,x-140,420 if near else 300,1040 if near else 940)]
def word(k):return (six if D[k][6]==6 else four)(1270 if V else 520,None if V else 470)
def bg(k,at):return bug(D[k][4],D[k][5],sub(k),*((60,1420) if V else (90,850)),at)
def b(k,pre,post,extra=(),punch=.8):
    c=D[k][1];pre*=BT;post*=BT;shot(k,c-pre,c+post,cams(k,pre,post)[:-1 if extra else 9]+list(extra),hit=[pre],punch=punch,ov=[(word(k),pre,1.6),(bg(k,pre),0,99)])
def rep(k,n,a=.5,z=.8):
    _,c,x,y=D[k][:4];near=y>350;w=(430 if near else 320) if V else (760 if near else 640)
    shot(k,c-a,c+z,[(c-a,x,y+20,w+40),(c+z,x,y,w)],speed=(a+z)/(n*BT),gain=0,ov=[(replay(60 if V else 90,1560 if V else 910),0,99)])
def spot(k,pre,post,n=2,feet=0): # stop n beats before the shot, 4-beat spotlight, play on
    c,x,y=D[k][1:4];pre*=BT;post*=BT;cam=cams(k,pre+n*BT,post);f0=c-n*BT
    shot(k,f0-pre,f0,cam,ov=[(bg(k,99),.25,99)])
    q=kf(cam,f0);sc=W/q[2];hh=q[2]*H/W;cy=cl(q[1],hh/2,934-hh/2);cx=cl(q[0],q[2]/2,1920-q[2]/2)
    shot(k,f0,f0,cam,freeze=4*BT,trans=False,hit=[0],gain=0,punch=.7,ov=[(player((x-cx)*sc+W/2,(y-cy)*sc+H/2-feet,340 if V else 220),0,4*BT)])
    shot(k,f0,c+post,cam,trans=False,hit=[n*BT],ov=[(word(k),n*BT,1.6),(bg(k,n*BT),0,99)])
def cold(L):
    for k,t,col in L:
        _,c,x,y=D[k][:4];shot(k,c-.25,c+2*BT-.25,[(0,x if V else x-150,(475 if y>350 else 360) if V else y+60,(490 if y>350 else 420) if V else 1000)],ov=[(slam(t,1400 if V else 560,170,col,x=None if V else 500),.05,.85)],hit=[0],trans=False,gain=.6,punch=.8)
def opening(k,a,z,n,big,line):
    _,_,x,_=D[k][:4];d=n*BT;shot(k,a,z,[(0,x if V else x-100,400,480 if V else 1000)],speed=(z-a)/d,blur=14,trans=False,hit=[0],gain=0,ov=[(title([('HOME XI v AWAY XI',.33 if V else .2,56,(170,195,255),.1),(big,.43 if V else .42,240 if V else 290,WHITE,.05),(line,.54 if V else .65,120,ORANGE,.3),('CLUB T30  |  19 DEC 2026',.62 if V else .8,48,WHITE,.5)]),0,d)])
def ending(k,a,z,n):
    x=D[k][2];d=n*BT;shot(k,a,z,[(0,x if V else x-100,400,480 if V else 1000)],speed=(z-a)/d,blur=16,gain=0,hit=[0],ov=[(endcard,0,d)])
D={'v1':('1.3',8.00,1080,230,0,4,4,1,0),'v2':('3.1',8.10,1100,230,5,9,4,2,0),'v3':('4.2',7.10,1095,230,9,13,4,3,0),'v4':('5.5',7.55,1100,230,13,17,4,4,0),'v5':('7.4',10.95,1085,230,18,22,4,5,0)}
cold([('v3','5 FOURS',WHITE),('v5','22 RUNS',WHITE),('v1','28 BALLS',ORANGE)])
opening('v3',8.3,10.5,6 if V else 8,'BATTER','22 (28)  |  5 FOURS')
if V:
    spot('v1',3,4,4,120);rep('v1',6);b('v2',3,4);b('v3',3,4);rep('v3',6);b('v4',3,4);rep('v4',6);b('v5',3,5,punch=1);rep('v5',6);ending('v5',12.5,14.5,12)
else:
    spot('v1',3,5,4,60);rep('v1',8)
    for k in('v2','v3','v4'):b(k,4,6);rep(k,8)
    b('v5',5,7,punch=1);rep('v5',8);ending('v5',12.5,14.7,14)
