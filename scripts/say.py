"""Voice worker of commentary.py (runs in the voices venv): speaks each line with a locked voice, listens back with Whisper, tries again when words or numbers differ."""
import sys,json,re,os,gc,difflib,numpy as np,soundfile as sf,torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel
from faster_whisper import WhisperModel
J=json.load(open(sys.argv[1],encoding='utf8'));CAST=J['cast'];jobs=J['jobs'];TRIES=3
ONES='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split();TENS='x x twenty thirty forty fifty sixty seventy eighty ninety'.split()
def words(n):
    n=int(n)
    if n<20:return ONES[n]
    if n<100:return TENS[n//10]+(' '+ONES[n%10] if n%10 else '')
    if n<1000:return ONES[n//100]+' hundred'+(' and '+words(n%100) if n%100 else '')
    return ' '.join(ONES[int(c)] for c in str(n))
spell=lambda t:re.sub(r'(\d+)\.(\d)',lambda m:words(m[1])+' point '+words(m[2]),t) # 21.1 overs
full=lambda t:re.sub(r'\d+',lambda m:words(m[0]),spell(t))
norm=lambda t:re.sub(r'[^a-z ]','',re.sub(r'[-\n]',' ',full(re.sub(r'\bl\W*b\W*w\b','lbw',t.lower())))).replace(' and ',' ').split()
NUM=set(ONES+TENS+['hundred','century','fifty','duck'])-{'x'}
def same(want,got): # likeness of the words, and are all the numbers right
    a,b=norm(want),norm(got);n=lambda w:[x for x in w if x in NUM];return difflib.SequenceMatcher(None,' '.join(a),' '.join(b)).ratio(),n(a)==n(b)
def trim(x,sr):
    e=np.flatnonzero(np.abs(x)>.015)
    if not len(e):return x
    x=x[max(0,e[0]-int(.03*sr)):e[-1]+int(.12*sr)].copy();k=min(len(x)//4,int(.02*sr));x[:k]*=np.linspace(0,1,k);x[-k:]*=np.linspace(1,0,k);return x
m=Qwen3TTSModel.from_pretrained(snapshot_download(J['model'],local_files_only=True),device_map='cuda:0' if torch.cuda.is_available() else 'cpu',dtype=torch.bfloat16,attn_implementation='sdpa')
ear=WhisperModel(snapshot_download('Systran/faster-whisper-small.en',local_files_only=True),device='cpu',compute_type='int8',cpu_threads=4)
bad=[]
for v in dict.fromkeys(j['voice'] for j in jobs):
    p=m.create_voice_clone_prompt(ref_audio=f"{J['voices']}/{v}.wav",ref_text=CAST[v]['ref_text']);todo=[j for j in jobs if j['voice']==v]
    for t in range(TRIES):
        left=[]
        for i in range(0,len(todo),6): # small groups: 8 GB card
            G=todo[i:i+6];torch.manual_seed(11+100*t+i);w,sr=m.generate_voice_clone(text=[full(j['text']) for j in G],language=['English']*len(G),voice_clone_prompt=p,max_new_tokens=400)
            for j,x in zip(G,w):
                x=trim(np.asarray(x,np.float32),sr);f=j['out']+'.try.wav';sf.write(f,x,sr);got=' '.join(s.text.strip() for s in ear.transcribe(f,language='en',beam_size=3,initial_prompt='Cricket commentary. Names: '+', '.join(sorted(set(re.findall(r'[A-Z][a-z]+',j['want'])))))[0]);r,num=same(j['want'],got);long=len(x)/sr>2+.55*len(norm(j['want']));sc=r-(.4 if not num else 0)-(.5 if long else 0)
                if sc>j.get('best',-9):j.update(best=sc,got=got,sec=round(len(x)/sr,1));os.replace(f,j['out'])
                else:os.remove(f)
                if j['best']<.86:left.append(j)
        todo=left
        if not todo:break
    bad+=todo
for j in jobs:print(f"{'CHECK' if j in bad else 'ok   '} {os.path.basename(j['out'])[:-4]:8} {j['voice']:12}{j['sec']:5} s  {j['want']}"+(f"   HEARD: {j['got']}" if j in bad else ''))
print(len(jobs)-len(bad),'of',len(jobs),'lines clear')
