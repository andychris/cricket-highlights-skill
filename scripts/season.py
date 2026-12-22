"""Season (or any compilation) reel from earlier matches, kept by finish.py in <videos folder>/_edit/<name>.
  python season.py <season_dir> <edit_dir> [<edit_dir>[:clip=hit,x,y,kind] ...]
Takes every moment of each edit that has a hit (balls in match.json); a bowling or other timeline edit has no balls, so name its moments:
  ".../_edit/Player_2for3:w1=25.8,1000,380,wicket:w2=10.8,1000,380,wicket"  (hit = second in that clip, as in its timeline.py)
Copies their clips into <season_dir>/src and writes <season_dir>/match.json as a team-style reel (team_reel), one ball per moment with
`team` = the match ("v AWAY XI  |  1 NOV"). Then: fill in the title and end card texts, wicket cards, pick music; prep.py frames; stills; finish."""
import sys,os,json,shutil,re
d=sys.argv[1];os.makedirs(f'{d}/src',exist_ok=True);M=None;balls=[];clips={};n=0
for a in sys.argv[2:]:
    e,*extra=re.split(r':(?=[A-Za-z]\w*=)',a);C=json.load(open(f'{e}/match.json',encoding='utf8'))
    if M is None:M={k:C[k] for k in('url','colors','crop_h','credit','role') if k in C}
    lab=C.get('season_label') or ('v '+C['teams'].split(' v ')[-1] if ' v ' in C.get('teams','') else '')+(f"  |  {C['event'].split('|')[-1].strip()}" if '|' in C.get('event','') else '')
    B=[q for q in C.get('balls',[]) if 'hit' in q]
    for x in extra:
        k,v=x.split('=');v=v.split(',');B.append(dict(clip=k,hit=float(v[0]),x=float(v[1]),y=float(v[2]),kind=v[3] if len(v)>3 else 'four',runs={'four':4,'six':6}.get(v[3] if len(v)>3 else 'four',0)))
    for q in B:
        n+=1;k=f"{'w' if q.get('kind')=='wicket' else 'b'}{n:02d}";src=C['clips'][q['clip']]
        for ext in('mp4','wav'):shutil.copy2(f"{e}/src/{q['clip']}.{ext}",f'{d}/src/{k}.{ext}')
        clips[k]=dict(src,start=0,dur=src.get('length',27))
        q=dict(q,clip=k,team=lab,who=q.get('who') or C.get('player',''),over=q.get('over','?'),from_edit=os.path.basename(e.rstrip('/\\')))
        if q.get('kind')=='wicket' and 'card' not in q:q['card']=['?','?','?']
        balls.append(q)
M.update(team_reel=True,clips=clips,balls=balls,player='',figures='',figures_line='',rows=[],headline='',subline='',teams='',event='',cold=['','',''],result='',scores='')
json.dump(M,open(f'{d}/match.json','w',encoding='utf8'),indent=1,ensure_ascii=False)
print('wrote',len(balls),'moments to',f'{d}/match.json:',', '.join(f"{q['clip']} {q.get('kind','four')} {q['team']}" for q in balls))
print('fill in: player, figures, figures_line, rows, headline, subline, teams, event, cold, result, scores, music; wicket cards marked ?')
