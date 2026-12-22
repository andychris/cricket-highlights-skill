# All-rounder, few moments: last-over fours, then the wickets. Runs inside render.py. V is True for Instagram.
# Every length is a whole number of beats (BT) of the track, so cuts and impacts land on the music; the drop is at the title.
BT=60/CFG['music']['bpm']
D={'f1':('29.1',11.30,2,6,1),'f2':('29.2',9.93,6,10,2)} # over, bat on ball, score before, after, fours
YC,YW=(1370,1400) if V else (790,780)
def camb(c,pre,post):return [(c-pre,980,440,500),(c-.1,940,370,410),(c+post,940,370,400)] if V else [(c-pre,900,465,1650),(c-1.1,860,420,1400),(c-.05,800,300,1000),(c+post,810,300,930)]
def bugf(k,at):
    o,c,a,z,n=D[k];return bug(a,z,(f'OVER {o}'+(f'   |   {n-1} x 4s' if n>1 else ''),f'OVER {o}   |   {n} x 4s'),*((60,1420) if V else (90,850)),at)
FOUR=four(1270 if V else 520,None if V else 470)
def rep(k,a,z,beats,cam,label=None):
    shot(k,a,z,cam,speed=(z-a)/(beats*BT),gain=0,ov=[(replay(60 if V else 90,1560 if V else 910),0,9)])
def repb(k,n):c=D[k][1];rep(k,c-.55,c+.75,n,[(c-.55,935,270,340),(c+.75,935,260,300)] if V else [(c-.55,900,250,720),(c+.75,900,220,600)])
def won(n):return burst('WICKET!',YW,250 if V else 230,accent=(6,),pips=2,lit=n)
# cold open: 3 x 2 beats
for k,c,x,y,t,col in(('w1',26.55,1000,400,'2 WICKETS',WHITE),('w2',11.55,1010,400,'3 RUNS',WHITE),('f1',11.30,940,350,'11 NOT OUT',ORANGE)):
    shot(k,c-.25,c+2*BT-.25,[(0,x,y,440 if V else 1000)] if V else [(0,x-160,y,1000)],ov=[(slam(t,1400 if V else 560,170,col,x=None if V else 500),.05,.8)],hit=[0],trans=False,gain=.6,punch=.8)
d=(6 if V else 9)*BT
shot('w1',26.6,28.6,[(0,1040,420,480 if V else 1000)],speed=2/d,blur=14,trans=False,hit=[0],gain=0,ov=[(title([('HOME XI v AWAY XI',.33 if V else .2,56,(170,195,255),.1),('2 FOR 3',.43 if V else .42,250 if V else 290,WHITE,.05),('PLAYER  #10',.54 if V else .65,140,ORANGE,.3),('CLUB T30  |  1 NOV 2026',.62 if V else .8,48,WHITE,.5)]),0,d)])
# batting: spotlight just before the first ball he hits
c=D['f1'][1];p1=(4 if V else 8)*BT;post=(4 if V else 8)*BT;f0=c-2*BT;cam=camb(c,2*BT+p1,post)
shot('f1',f0-p1,f0,cam,ov=[(tag('LAST OVER OF THE INNINGS',60 if V else 90,1480 if V else 910,56 if V else 50),.2,p1)])
q=kf(cam,f0);sc=W/q[2];hh=q[2]*H/W;cy=cl(q[1],hh/2,934-hh/2);cx=cl(q[0],q[2]/2,1920-q[2]/2)
shot('f1',f0,f0,cam,freeze=4*BT,trans=False,hit=[0],gain=0,punch=.7,ov=[(player((935-cx)*sc+W/2,(250-cy)*sc+H/2,360 if V else 230),0,4*BT)])
shot('f1',f0,c+post,cam,trans=False,hit=[2*BT],ov=[(FOUR,2*BT,1.6),(bugf('f1',2*BT),0,9)])
repb('f1',7 if V else 10)
c=D['f2'][1];pre,post=(3*BT,5*BT) if V else (6*BT,9*BT)
shot('f2',c-pre,c+post,camb(c,pre,post),hit=[pre],ov=[(FOUR,pre,1.6),(bugf('f2',pre),0,9)])
repb('f2',7 if V else 10)
# bowling
def wkt(k,c,pre,post,cam,n,t,crd):
    shot(k,c-pre*BT,c+post*BT,cam,hit=[pre*BT],ov=[(tag(t,60 if V else 90,1480 if V else 910,56 if V else 50),.25,pre*BT-.35),(won(n),pre*BT,1.7),(card(*crd,YC),(pre+4)*BT,(post-4)*BT-.1)])
if V:
    wkt('w1',25.8,7,12,[(22.8,1170,465,523),(24.6,1080,440,480),(25.8,960,400,440),(27.4,1020,420,460),(29,980,430,470),(30.95,580,430,480)],1,'FIRST BALL OF THE SPELL',('BATTER A','LBW BOWLER  |  AWAY XI 38/5','11 (12)'))
    rep('w1',25.0,26.9,8,[(25,1080,380,450),(25.8,970,360,420),(26.9,1000,380,400)])
    wkt('w2',10.8,6,11,[(8.2,1130,465,523),(9.6,1110,430,480),(10.8,970,390,440),(12,1030,400,440),(13.6,930,420,450),(15.5,580,430,470)],2,'OVER 12.4  |  AWAY XI 53/5',('BATTER B','LBW BOWLER  |  AWAY XI 53/6','7 (12)'))
    rep('w2',10.0,11.9,8,[(10,1070,370,450),(10.8,960,350,420),(11.9,1020,380,400)])
else:
    wkt('w1',25.8,11,13,[(21.1,1080,465,1650),(24.6,1040,440,1400),(25.8,960,380,1100),(27.4,980,400,1050),(29.4,900,420,1150),(31.4,760,440,1400)],1,'FIRST BALL OF THE SPELL   |   AWAY XI 38/4',('BATTER A','LBW BOWLER  |  AWAY XI 38/5','11 (12)'))
    rep('w1',24.8,27.4,12,[(24.8,1010,360,900),(25.8,930,330,820),(27.4,960,350,700)])
    wkt('w2',10.8,10,16,[(6.5,1080,465,1650),(9.6,1040,440,1400),(10.8,960,380,1100),(12,980,390,1050),(13.6,900,400,1100),(17.7,700,440,1500)],2,'OVER 12.4   |   AWAY XI 53/5',('BATTER B','LBW BOWLER  |  AWAY XI 53/6','7 (12)'))
    rep('w2',9.8,12.4,12,[(9.8,1020,360,900),(10.8,930,330,820),(12.4,970,350,700)])
d=(12 if V else 15)*BT
shot('w2',12.0,15.0,[(0,880,430,480 if V else 1000)],speed=3/d,blur=16,gain=0,hit=[0],ov=[(endcard,0,d)])
