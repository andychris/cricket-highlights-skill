"""Join several Mixkit tracks into one long bed at one tempo, so a long edit (a full match) stays on the beat.
  python music_mix.py <out.mp3> <bpm> <seconds> [track.mp3 ...]
Without track names: every track in music/tracks.json within 25% of the tempo, fastest-changing order kept as listed.
Each track is stretched to <bpm>, cut at its first beat into whole 8-beat phrases and levelled; credits go to <out>.json.
In match.json: "music": {"file": "<out.mp3>", "from": 0, "bpm": <bpm>}."""
import json,os,subprocess,sys,numpy as np
out,bpm,need=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]);M=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','music')
T=json.load(open(M+'/tracks.json',encoding='utf8'))['tracks'];names=sys.argv[4:] or [n for n,t in T.items() if abs(t['bpm']/bpm-1)<=.25]
SR=48000;phrase=8*60/bpm;parts=[];used=[];have=0
while have<need+5:
    for n in names:
        t=T[n];r=bpm/t['bpm']
        if not os.path.exists(f'{M}/{n}'):sys.exit(f'{n} missing: run get_music.py')
        x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(t.get('first_beat',0)),'-i',f'{M}/{n}','-af',f'atempo={r:.5f}','-ac','2','-ar',str(SR),'-f','f32le','-'],check=True,capture_output=True).stdout,np.float32).reshape(-1,2)
        x=x[:int(len(x)/SR//phrase*phrase*SR)].copy()
        if len(x)<SR:continue
        f=int(.02*SR);x[:f]*=np.linspace(0,1,f)[:,None];x[-f:]*=np.linspace(1,0,f)[:,None];x*=.12/(np.sqrt((x**2).mean())+1e-6)
        parts.append(x);have+=len(x)/SR
        if n not in used:used.append(n)
        if have>=need+5:break
    if not parts:sys.exit('no usable tracks')
y=np.concatenate(parts);p=subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-b:a','320k',out],input=np.clip(y,-1,1).astype(np.float32).tobytes())
cred=[f'"{T[n]["title"]}" by {T[n]["by"]}' for n in used];json.dump(dict(bpm=bpm,seconds=round(have,1),credits=cred),open(os.path.splitext(out)[0]+'.json','w',encoding='utf8'),indent=1,ensure_ascii=False)
print(round(have,1),'s of music;','Mixkit: '+', '.join(cred))
