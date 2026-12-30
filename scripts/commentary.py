"""AI commentary for an edit: our own commentators (voices/, made from written descriptions, never a copy of a real person). Free, runs offline.
  python commentary.py setup                     once: the voice engine and models (about 15 GB) in ~/.cricket-highlights/voices; `setup kokoro` = the small spare engine
  python commentary.py samples <out_dir> "text"  every commentator says the same line
  python commentary.py lines <match_dir>         writes vo/lines.json (key -> [commentator, text]) from match.json with lines.py; read it, fix it, then
  python commentary.py voice <match_dir> [keys]  makes vo/<key>.wav (all, or only these keys), listens back to each and says which lines to check
Keys: a ball's clip (live moment), <clip>_r (its replay) and the cards intro toss inn1 break inn2 result potm outro (fullmatch.py).
match.json "sound": {"commentary": {"cast": "solo"}}: solo = the caller only (default for Reels), duo = with the expert on replays (default for a full match);
  "voices": {"caller": 2, "storyteller": 1, "expert": 2}: which of our voices; `lines` fills in what is missing with the ones used longest ago;
  "voice": one name for every line (caller_1, or a Kokoro name such as am_fenrir); "every_four": true = a call on every four.
How names are said: ~/.cricket-highlights/names.json {"Siobhan": "Shi vawn"}; used for the voice only, never on screen."""
import json,os,sys,subprocess,urllib.request,re
import lines as bank
ROOT=os.path.join(os.path.expanduser('~'),'.cricket-highlights');BIN,EXE=('Scripts','python.exe') if os.name=='nt' else ('bin','python')
HOME=os.path.join(ROOT,'kokoro');PY=os.path.join(HOME,'venv',BIN,EXE);QH=os.path.join(ROOT,'voices');QPY=os.path.join(QH,'venv',BIN,EXE)
VOICES=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','voices');CAST=json.load(open(VOICES+'/voices.json',encoding='utf8'))
MODEL='Qwen/Qwen3-TTS-12Hz-1.7B-Base'
def cast(d): # who speaks in this video: match.json "voices", the rest are those used longest ago; written to match.json so that it stays the same
    f=d+'/match.json';c=json.load(open(f,encoding='utf8'));o=c.setdefault('sound',{}).get('commentary') or {};v=dict(o.get('voices') or {});u=ROOT+'/voices_used.json';U=json.load(open(u)) if os.path.exists(u) else []
    for r in('caller','storyteller','expert'):
        A=[k for k in CAST if CAST[k]['role']==r]
        if f'{r}_{v.get(r)}' not in A:
            if v.get(r) is not None:sys.exit(f'no voice {r} {v[r]}: choose from '+', '.join(A))
            v[r]=int(min(A,key=lambda k:max((i for i,x in enumerate(U) if x==k),default=-1)).split('_')[1])
    if v!=o.get('voices'):
        c['sound']['commentary']=dict(o,voices=v);json.dump(c,open(f,'w',encoding='utf8'),indent=1,ensure_ascii=False);U+=[f'{r}_{n}' for r,n in v.items()];os.makedirs(ROOT,exist_ok=True);json.dump(U[-60:],open(u,'w'))
    print('voices:',', '.join(f"{r} {n} ({CAST[f'{r}_{n}']['about']})" for r,n in v.items()));return v
URL='https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/';FILES=['kokoro-v1.0.onnx','voices-v1.0.bin']
SAY='''import sys,json,soundfile as sf
from kokoro_onnx import Kokoro
k=Kokoro(sys.argv[1]+'/kokoro-v1.0.onnx',sys.argv[1]+'/voices-v1.0.bin')
for j in json.load(open(sys.argv[2],encoding='utf8')):
    a,sr=k.create(j['text'],voice=j['voice'],speed=j['speed'],lang='en-gb' if j['voice'][0]=='b' else 'en-us');sf.write(j['out'],a,sr);print(j['out'],round(len(a)/sr,1))
'''
def run_jobs(jobs):
    if not all(os.path.exists(os.path.join(HOME,f)) for f in FILES):sys.exit('run: python commentary.py setup')
    open(os.path.join(HOME,'say.py'),'w').write(SAY);jf=os.path.join(HOME,'jobs.json');json.dump(jobs,open(jf,'w',encoding='utf8'))
    subprocess.run([PY,'-I',os.path.join(HOME,'say.py'),HOME,jf],check=True)
def said(t): # spelling for the voice
    p=ROOT+'/names.json';N=json.load(open(p,encoding='utf8')) if os.path.exists(p) else {}
    for k,v in N.items():t=re.sub(rf'\b{re.escape(k)}\b',v,t,flags=re.I)
    return t
def make(jobs): # jobs: text, voice, out, speed. Our own voices with Qwen3-TTS on the graphics card, any other name with Kokoro
    jobs=[dict(j,text=said(j['text']),want=j['text']) for j in jobs];own=[j for j in jobs if j['voice'] in CAST];rest=[j for j in jobs if j['voice'] not in CAST]
    if rest:run_jobs(rest)
    if own:
        if not os.path.exists(QPY):sys.exit('run: python commentary.py setup')
        jf=QH+'/jobs.json';json.dump(dict(voices=os.path.abspath(VOICES),cast=CAST,model=MODEL,jobs=own),open(jf,'w',encoding='utf8'))
        subprocess.run([QPY,os.path.join(os.path.dirname(os.path.abspath(__file__)),'say.py'),jf],check=True,env=dict(os.environ,PYTHONUTF8='1'))
def name(s): # ALEX #10 -> Alex, SAM K -> Sam (last initials are not said)
    W=re.sub(r'\s*(#\d+|\(.*?\))','',s).split()
    while len(W)>1 and len(W[-1])<=2:W.pop()
    return ' '.join(w if len(w)<=2 else w.capitalize() for w in W)
def how(s): # scorecard dismissal -> spoken words
    s=s.strip();m=re.match(r'c & b (.+)',s)
    if m:return f'caught and bowled by {name(m[1])}'
    m=re.match(r'c (.+?) b (.+)',s)
    if m:return f'caught by {name(m[1])}, off {name(m[2])}'
    m=re.match(r'st (.+?) b (.+)',s)
    if m:return f'stumped by {name(m[1])}, off {name(m[2])}'
    m=re.match(r'lbw b (.+)',s)
    if m:return f'L B W, to {name(m[1])}'
    m=re.match(r'b (.+)',s)
    if m:return f'bowled by {name(m[1])}'
    m=re.match(r'run out \(?([^)]*)\)?',s,re.I)
    if m:return 'run out'+(f' by {name(m[1])}' if m[1] else '')
    return name(s)
def speak(s): # card text (capitals) -> words the voice reads well: 243/7 -> 243 for 7, | -> comma, DLS -> D L S
    s=re.sub(r'(\d+)/(\d+)',r'\1 for \2',s.replace('|',',')).lower()
    s=re.sub(r'\((\d+) overs\)',r'from \1 overs',re.sub(r'\bcc\b','',s)) # HOME TEAM CC is just Home Team when spoken
    for ab in('dls','mvp'):s=re.sub(rf'\b{ab}\b',' '.join(ab.upper()),s)
    s=re.sub(r'\s+',' ',re.sub(r'\s+([,.!])',r'\1',s)).strip();return s[:1].upper()+s[1:]
def lines(d):
    cast(d)
    c=json.load(open(d+'/match.json',encoding='utf8'));I=c.get('info',{});o=(c.get('sound') or {}).get('commentary') or {};duo=o.get('cast','duo' if c.get('full_match') else 'solo')=='duo'
    L={k:list(v) for k,v in bank.calls(c,name,how,o.get('every_four')).items() if v[1] and (duo or not k.endswith('_r'))}
    if c.get('full_match'):
        X=[x[0] for x in I.get('xi',[['',''],['','']])]
        T=dict(intro=f"Welcome to the full match highlights! {X[0]} take on {X[1]}.",toss=I.get('toss','')+', '+I.get('toss_line','')+'.',
                 inn1=I.get('inn1',[''])[0]+'.',inn2=I.get('inn2',[''])[0]+'.',result='. '.join(r[0] for r in (I.get('result') or [])[::max(1,len(I.get('result') or [])-1)])+'!',
                 potm="Player of the match, "+name(I['potm'][1][0][0])+'!' if I.get('potm') else '',outro="Thanks for watching!",
                 **{'break':'. '.join([I['break'][0][0]]+([I['break'][-1][0]] if len(I['break'])>1 else []))+'.' if I.get('break') else ''})
        for k in('intro','toss','inn1','inn2','result','potm','break'):T[k]=speak(T[k])
        L.update({k:['caller' if k=='result' else 'storyteller',v] for k,v in T.items() if v})
    os.makedirs(d+'/vo',exist_ok=True);p=d+'/vo/lines.json'
    if os.path.exists(p) and '--force' not in sys.argv:sys.exit(p+' exists (edited by hand?): use --force to overwrite')
    json.dump(L,open(p,'w',encoding='utf8'),indent=1,ensure_ascii=False);print(len(L),'lines in',p,'- read them, fix names/numbers, then: commentary.py voice',d)
a=sys.argv[1:]
if a[0]=='setup' and a[1:]==['kokoro']:
    os.makedirs(HOME,exist_ok=True)
    if not os.path.exists(PY):subprocess.run([sys.executable,'-m','venv',os.path.join(HOME,'venv')],check=True);subprocess.run([PY,'-m','pip','install','-q','kokoro-onnx','soundfile'],check=True)
    for f in FILES:
        p=os.path.join(HOME,f);want=int(urllib.request.urlopen(urllib.request.Request(URL+f,method='HEAD')).headers['Content-Length'])
        if os.path.exists(p) and os.path.getsize(p)==want:print('have',f);continue
        urllib.request.urlretrieve(URL+f,p);ok=os.path.getsize(p)==want;print('got' if ok else 'INCOMPLETE, run setup again:',f)
elif a[0]=='setup':
    os.makedirs(QH,exist_ok=True);pip=lambda *x:subprocess.run([QPY,'-m','pip','install','-q',*x],check=True)
    if not os.path.exists(QPY):subprocess.run([sys.executable,'-m','venv',QH+'/venv'],check=True)
    pip('torch==2.11.0','torchaudio==2.11.0','--index-url','https://download.pytorch.org/whl/cu128');pip('qwen-tts==0.1.1','faster-whisper==1.2.1','soundfile')
    subprocess.run([QPY,'-c',f"from huggingface_hub import snapshot_download as s;s('{MODEL}');s('Systran/faster-whisper-small.en')"],check=True);print('ready')
elif a[0]=='samples':
    os.makedirs(a[1],exist_ok=True);make([dict(text=a[2],voice=v,speed=1,out=f'{a[1]}/{v}.wav') for v in CAST])
elif a[0]=='lines':lines(a[1])
elif a[0]=='voice':
    d=a[1];c=(json.load(open(d+'/match.json',encoding='utf8')).get('sound') or {}).get('commentary') or {}
    L={k:v if isinstance(v,list) else [None,v] for k,v in json.load(open(d+'/vo/lines.json',encoding='utf8')).items() if len(a)<3 or k in a[2:]} # older files: text only
    v=cast(d) if any(w in('caller','storyteller','expert') for w,_ in L.values()) and not c.get('voice') else {}
    make([dict(text=t,voice=c.get('voice') or (f'{w}_{v[w]}' if w in v else w) or 'am_fenrir',speed=c.get('speed',1.12),out=f'{d}/vo/{k}.wav') for k,(w,t) in L.items()])
