"""What the commentators say: a line bank per situation. A line only claims what match.json knows (never where the ball went), and is not repeated in a video.
{w} batter, {o} out batter, {b} bowler, {f} fielder, {r} the out batter's runs, {s} runs now, {n} needed, {l} balls left."""
import random,re
BANK={
'six':["{w}, that is huge! Six!","Oh, he has got all of that! Six for {w}!","{w} goes big! And it's gone! Six!","That's out of here! What a strike from {w}!","Up it goes, and it's six more! {w}!","Clean as you like from {w}! Six!",
 "{w} launches it! Maximum!","That is massive! {w} clears the rope!","No need to run for those! Six for {w}!","What a hit! {w}! Six!","Boom! {w} sends it over the rope!","He's middled that! {w}, six runs!","Take a bow, {w}! That's a big, big six!","All the way! That's six for {w}!"],
'six_again':["Again! {w} does it again! Another six!","Oh, he's not finished! {w}! Six more!","Two in a row! {w} is on fire!","Same result! {w}, over the rope once more!"],
'four_first':["{w} gets us under way, with a boundary!","And there's the first boundary! {w} is up and running!","{w} finds the rope! The first four of the innings!","That's the start they wanted! Four for {w}!"],
'four':["{w} finds the gap! Four!","Beautifully played by {w}! Four runs!","That races away! Four for {w}!","Nobody is stopping that! {w}, four!","Cracking shot! {w} gets four!","{w} picks up another boundary!"],
'wicket':["Gone! {o}, {how}!","That's the breakthrough! {o}, {how}!","He's got him! {o}, {how}!","Big wicket! {o} has to go, {how}!","And that is out! {o}, {how}!","The celebrations begin! {o}, {how}!"],
'bowled':["Bowled him! {b} gets {o}!","Into the stumps! {o} is bowled by {b}!","Timber! {b} knocks over {o}!","Cleaned him up! {b} gets {o}!"],
'caught':["In the air, and taken! {f} catches {o}!","Caught! {f} holds on, and {o} is gone!","Safe hands from {f}! {b} gets {o}!","{b} strikes! {o}, caught by {f}!","Up it goes, and {f} takes it! {o} is out!","That's a good catch! {f} sends {o} on his way!"],
'candb':["Caught and bowled! {b} does it all himself! {o} is gone!","He takes it himself! {b}, caught and bowled! {o} is out!"],
'lbw':["Big appeal, and up goes the finger! {o}, L B W to {b}!","Trapped in front! {b} gets {o}, L B W!","That's plumb! {o} is L B W, to {b}!"],
'stumped':["Stumped! {f} is quick as a flash, and {o} is gone!","Out of his ground! {o}, stumped by {f}!"],
'runout':["Run out! {o} is short of his ground!","Disaster in the middle! {o} is run out!"],
'duck':[" And he goes without scoring!"," For a duck!"," He did not trouble the scorers!"],
'big':[" What an innings, though! {r} runs!"," He made {r}, and he made them count!"," That is the big one! {r} to his name!"],
'double':[" Two in no time!"," They are striking again and again!"],
'last':[" And that is the last wicket! All out!"],
'fifty':["That's fifty for {w}! What a knock!","And there it is! Half century for {w}!","Raise the bat, {w}! That's a brilliant fifty!"],
'hundred':["One hundred! {w}, what an innings!","It's a century! Take a bow, {w}!","A magnificent hundred for {w}!"],
'need':["{n} needed, from {l} balls.","They still need {n}, off {l}."],
'expert_six':["Just watch the swing of the bat there. Full commitment.","Have another look at that. That is a proper cricket shot.","See the bat speed? Once he decides to go, he really goes.","One more look at that. Lovely, clean contact.","And again, in slow motion. The bowler can only watch.","You do not stop those. You just admire them.","That is brave batting, and it came off.","Every fielder turns around, and nobody moves.","Here is the swing again. No half measures.","Watch it one more time. You can hear that one from here.","That will hurt the bowler, and it will hurt the figures.","Slow it right down. That is the shot of a confident batter."],
'expert_wicket':["Have another look. The bowler gets his reward.","Watch it again. That is a big moment in this match.","Here it is once more. Pressure brings wickets.","Slow it down, and enjoy that one again.","That is what the fielding side was waiting for.","One more look, and you can see why they are celebrating.","The plan works, and the batter has to walk.","And there it is again. A new batter has to start from zero now.","That one will feel good for the whole team.","Look at it again. Cricket can change in one ball.","The replay says it all. That is a fine piece of cricket.","Big moment, big smiles all around."],
'expert_four':["Nice balance, and good timing. That is all you need.","One more time, because it deserves it."]}
class Deck: # deals the lines of a situation without repeating one until all are used
    def __init__(self,seed):self.R=random.Random(seed);self.D={}
    def __call__(self,k,**v):
        d=self.D.setdefault(k,[])
        if not d:d+=self.R.sample(BANK[k],len(BANK[k]))
        i=next((i for i,l in enumerate(d) if all(v.get(x) not in(None,'','?') for x in re.findall(r'{(\w+)}',l))),None)
        return d.pop(i).format(**v) if i is not None else ''
def dismissal(h,name): # scorecard dismissal -> situation, bowler, fielder
    h=(h or '').strip()
    for p,k in((r'c (?:&|and) b (?P<b>.+)','candb'),(r'c (?P<f>.+?) b (?P<b>.+)','caught'),(r'st (?P<f>.+?) b (?P<b>.+)','stumped'),(r'lbw b (?P<b>.+)','lbw'),(r'b (?P<b>.+)','bowled'),(r'run out.*','runout')):
        m=re.fullmatch(p,h,re.I)
        if m:g=m.groupdict();return k,name(g.get('b') or ''),name(g.get('f') or '')
    return 'wicket','',''
def calls(c,name,how,every=False): # match.json -> {clip: (character, line)}; clip+'_r' = a second line for the replay
    deck=Deck(f"{c.get('scorecard') or c.get('url')} {c.get('player')} {c.get('figures')}");L={};first=set();prev=None;lastw=None
    ov=lambda q:(lambda m:int(m[1])*6+int(m[2]) if m else None)(re.match(r'(\d+)\.(\d)',str(q.get('over',''))))
    for q in c.get('balls',[]):
        k,w,inn,o=q['clip'],name(q.get('who') or c.get('headline','')),q.get('inn',1),ov(q);t=''
        if q.get('kind')=='wicket':
            out,h,sc=((q.get('card') or [])+['']*3)[:3];kind,b,f=dismissal(h,name);b=b or (w if kind!='runout' else '');m=re.match(r'\s*(\d+)',str(sc));r=int(m[1]) if m else None
            v=dict(o=name(out),b=b,f=f,r=r,how=how(h));t=deck(kind,**v) or deck('wicket',**v)
            if re.search(r'/10$|ALL OUT',str(q.get('team',''))):t+=deck('last')
            elif lastw is not None and o is not None and lastw[0]==inn and 0<o-lastw[1]<=6:t+=deck('double')
            elif r==0:t+=deck('duck')
            elif r and r>=40:t+=deck('big',r=r)
            if o is not None:lastw=(inn,o)
            L[k]=('caller',t);L[k+'_r']=('expert',deck('expert_wicket'))
        else:
            six=q.get('runs')==6;b,a=q.get('before'),q.get('after');mark=next((n for m,n in((100,'hundred'),(50,'fifty')) if isinstance(b,int) and isinstance(a,int) and b<m<=a),None)
            again=six and prev and prev[0]==w and prev[1]==inn and o is not None and prev[2]==o-1
            if six:t=deck('six_again' if again else 'six',w=w)
            elif inn not in first:t=deck('four_first' if c.get('full_match') else 'four',w=w) # only a full match shows every ball
            elif mark or every:t=deck('four',w=w)
            if mark:t+=' '+deck(mark,w=w)
            if t:L[k]=('caller',t.strip())
            if six:L[k+'_r']=('expert',deck('expert_six'))
            prev=(w,inn,o) if six else None
        first.add(inn)
    return L
