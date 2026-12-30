"""Colours for the TV looks. match.json "palette": a name below, "team" (made from "colors"), or your own {"main":[r,g,b],"edge":[..],"pop":[..],"glow":[..],"deep":[..]}.
main: big words and numbers, edge: frames and shadows, pop: second accent, glow and deep: light and dark of the background."""
P={'lime':((214,255,62),(255,52,140),(40,225,255),(150,20,120),(26,6,48)),      # the default of the neon look
   'fire':((255,206,48),(255,62,36),(255,140,60),(150,34,14),(40,8,6)),
   'ocean':((96,240,255),(38,112,255),(130,255,205),(14,84,150),(4,16,48)),
   'royal':((255,150,34),(44,112,255),(130,196,255),(24,62,170),(5,12,44)),      # blue and orange
   'gold':((255,212,96),(196,138,44),(255,240,196),(96,70,26),(20,14,8)),
   'mint':((140,255,190),(150,84,255),(255,230,110),(70,40,150),(14,8,40))}
def mix(a,b,q):return tuple(int(u+(v-u)*q) for u,v in zip(a,b))
def style(c,fmt=None): # "neon", or one per format: {"ig":"neon","yt":"clean"}
    s=c.get('style') or 'neon'
    if isinstance(s,dict):s=s.get(fmt or 'ig','neon')
    if s not in('neon','night','clean','classic'):raise SystemExit(f'style {s}: use neon, night, clean or classic')
    return s
def palette(c): # None: the look's own colours
    p=c.get('palette')
    if not p:return None
    t,a,d=[tuple(c['colors'][k]) for k in('team','accent','dark')]
    team=(a,t,mix(t,(255,255,255),.55),mix(d,t,.55),mix(d,(0,0,0),.2))
    if p=='team':return team
    if isinstance(p,dict):return tuple(tuple(p.get(k) or team[i]) for i,k in enumerate(('main','edge','pop','glow','deep')))
    if p not in P:raise SystemExit(f'palette {p}: use team, {", ".join(P)} or your own colours')
    return P[p]
