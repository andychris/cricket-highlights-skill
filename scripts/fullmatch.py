# Full-match highlights (YouTube 16:9), run by render.py when match.json has "full_match": true (and "team_reel": true, "balls" from score.py pick).
# Intro cards, every boundary and wicket of both innings with replays for sixes and wickets, innings break, last wicket, play ends / result,
# Player of the Match, MVP, best performances, end card. All facts come from match.json "info":
#   cold [3 clips], title_shot, bg [8 clips for the cards], end_shot, last_wicket, event_line, match_lines, toss, toss_line,
#   xi [[team, [names]], [team, [names]]], form [[team, "LWLLW"], ...], inn1 [big, small], inn2 [big, small], break / result / potm[1] / mvp / best:
#   lists of [text, size, [r,g,b]]; potm [clip, lines]. Each ball needs "inn": 1 or 2. Sounds: batter.py say()/crowd(), keys intro toss inn1 break inn2 result potm outro.
INFO=CFG['info']
def board(head,lines,sub=None,chips=None): # big panel: head on an orange bar, then lines (text, size, colour); chips: rows of (label, 'WLWLL')
    def o(f,t,d):
        q=eo(t/.35)*(1-ss((t-d+.3)/.3));f*=1-.55*q
        w=W*.74;x=W/2-w/2;y0=H*.14
        para(f,x,y0,w*q,104,ORANGE,.97)
        if q>.6:blit(f,text(head,72,NAVY,shadow=False),W/2,y0+52,1,cl((q-.6)/.4))
        if sub and q>.6:blit(f,text(sub,40,(200,215,255)),W/2,y0+150,1,cl((q-.6)/.4))
        y=y0+(215 if sub else 175)
        for i,(s,sz,col) in enumerate(lines):
            sz=int(sz*1.3);a=eo((t-.35-i*.09)/.3)
            if a>0:
                while sz>30 and textw(s,sz)>w*.95:sz-=2
                blit(f,text(s,sz,tuple(col)),W/2-(1-a)*60,y+sz*.55,1,a)
            y+=sz*1.18
        for j,(lab,res) in enumerate(chips or []):
            yy=y+25+j*130;a=eo((t-.5-j*.2)/.3)
            if a<=0:continue
            blit(f,text(lab,54),x+20,yy+42,1,a,'l');cx=x+w-6*96
            for i,r in enumerate(res):
                b=eo((t-.7-j*.2-i*.08)/.25)
                if b>0:para(f,cx+i*96,yy,82,84,(40,170,80) if r=='W' else (205,45,45),.97*b);blit(f,text(r,58),cx+i*96+45,yy+43,1,b)
    return o
def xi(f,t,d): # both playing XIs side by side
    q=eo(t/.35)*(1-ss((t-d+.3)/.3));f*=1-.6*q
    for side,(team,names) in enumerate(INFO['xi']):
        x=W*(.07+.47*side);w=W*.40;y=H*.1
        para(f,x,y,w*q,96,BLUE if side==0 else (200,28,40),.97)
        if q>.6:blit(f,text(team,60),x+w/2,y+48,1,cl((q-.6)/.4))
        for i,n in enumerate(names):
            a=eo((t-.3-i*.05-side*.15)/.3)
            if a>0:blit(f,text(n,40),x+20+(1-a)*40,y+140+i*55,1,a,'l')
if STY!='classic':board,xi=style_board,style_xi # the chosen TV look (styles.py)
def bgshot(k,n,ov,a=1.2,voice=None,vat=.4): # n beats of a slowed, blurred moment under a card
    if voice:
        z=len(AUDIO_EXTRA);say(voice,now+vat)
        if len(AUDIO_EXTRA)>z:n=max(n,2*math.ceil((_talk[0]+.3-now)/BT/2)) # the card stays until its line is finished
    c,x=D[k][1:3];d=n*BT;shot(k,c+a,c+a+2.2,[(0,x-100,400,1000)],speed=2.2/d,blur=16,gain=0,hit=[0],ov=[(ov,0,d)])
def header(k,big,small,voice,n=6): # innings header over the start of the first moment
    bgshot(k,n,title([(small,.36,60,(170,195,255),.1),(big,.5,170,WHITE,.05),(INFO['event_line'],.66,48,ORANGE,.35)]),a=-2.5,voice=voice,vat=.3)
def moments(keys):
    for k in keys:
        six_=D[k][6]==6;full=WK(k) or six_
        if WK(k):wk(k,4,11)
        else:
            u=ump(k) if six_ and BALL[k].get('umpire') else ()
            b(k,4,round(6.7/BT) if u else 6,u,1 if full else .6)
        if full:rep(k,8)
rows=lambda key:[(s,sz,col) for s,sz,col in INFO[key]]
KEYS=list(D);I1=[k for k in KEYS if BALL[k]['inn']==1];I2=[k for k in KEYS if BALL[k]['inn']==2]
cold([(INFO['cold'][0],CFG['cold'][0],WHITE),(INFO['cold'][1],CFG['cold'][1],WHITE),(INFO['cold'][2],CFG['cold'][2],ORANGE)])
say('intro',now+.3);opening(INFO['title_shot'],8)
bgshot(INFO['bg'][0],10,board('MATCH DAY',[(s,64 if i==0 else 50,WHITE if i==0 else (200,215,255)) for i,s in enumerate(INFO['match_lines'])]))
bgshot(INFO['bg'][1],8,board('TOSS',[(INFO['toss'],80,WHITE),(INFO['toss_line'],50,ORANGE)]),voice='toss')
bgshot(INFO['bg'][2],14,xi)
bgshot(INFO['bg'][3],10,board('RECENT FORM',[],sub='LAST 5 RESULTS BEFORE THIS MATCH, NEWEST FIRST',chips=INFO['form']))
header(I1[0],*INFO['inn1'],'inn1')
moments(I1)
bgshot(INFO['bg'][4],14,board('INNINGS BREAK',rows('break')),voice='break',vat=.5)
header(I2[0],*INFO['inn2'],'inn2')
moments(I2)
rep(INFO['last_wicket'],10)
crowd('win',now,.5);bgshot(INFO['bg'][5],10,board(INFO.get('result_head','RESULT'),rows('result')),voice='result',vat=.6)
bgshot(INFO['potm'][0],12,board('PLAYER OF THE MATCH',[(s,sz,col) for s,sz,col in INFO['potm'][1]]),a=-1.5,voice='potm',vat=.5)
bgshot(INFO['bg'][6],12,board('MVP  |  MOST VALUABLE PLAYER',rows('mvp'),sub='CRICHEROES MVP POINTS'))
bgshot(INFO['bg'][7],12,board('BEST PERFORMANCES',rows('best')))
say('outro',now+1.5);ending(INFO['end_shot'],16)
