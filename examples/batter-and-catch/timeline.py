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
D={'s1':('9.1',8.50,1115,270,3,7,4,1,0),'s2':('10.4',6.70,1115,270,7,13,6,1,1),'s3':('15.5',7.85,1165,440,15,19,4,2,1)}
cold([('s1','32 RUNS',WHITE),('s2','ONE SIX',ORANGE)])
shot('c1',46.7,46.7+2*BT,[(0,1290 if V else 1150,430,470 if V else 1100)],ov=[(slam('AND A CATCH',1400 if V else 800,170,WHITE),.05,.85)],hit=[0],trans=False,gain=.6,punch=.8)
opening('s2',7.4,9.4,6 if V else 8,'FIELDER','32 (45)  +  A CATCH')
c=6.7
ump=[(c+2.6,1140,400,440),(c+3.8,1400,440,500),(c+6.8,1405,440,480)] if V else [(c+2.8,1000,350,1050),(c+4.4,1180,430,1050),(c+7,1190,430,960)] # umpire signals the six
def catch(pre,post,cam):
    h=46.75;Y=1390 if V else 800
    shot('c1',h-pre*BT,h+post*BT,cam,hit=[pre*BT],ov=[(tag('IN THE FIELD  |  OVER 20.5' if V else 'IN THE FIELD   |   OVER 20.5   |   AWAY 179/7',60 if V else 90,1480 if V else 910,56 if V else 50),.25,pre*BT-.4),(burst('CAUGHT!',Y,250 if V else 230,accent=(6,)),pre*BT,1.6),(card('BATTER C','CAUGHT FIELDER  |  BOWLED BOWLER','4 (3)',1370 if V else 790),(pre+4)*BT,(post-4)*BT-.1)])
if V:
    spot('s1',4,4,2,110);rep('s1',8);b('s2',4,14,ump,punch=1);rep('s2',8);b('s3',4,6);rep('s3',8)
    catch(8,10,[(42.9,1310,440,500),(46.3,1290,430,490),(47.3,1280,410,430),(51.6,1290,400,430)]);ending('s1',12,14.5,12)
else:
    spot('s1',5,6,2,55);rep('s1',10);b('s2',6,14,ump,punch=1);rep('s2',10);b('s3',6,8);rep('s3',10)
    catch(10,12,[(41.9,1250,440,1536),(43.4,1270,420,1300),(46,1260,400,1250),(47.5,1250,380,1000),(52.6,1200,400,1200)]);ending('s1',12,14.5,14)
