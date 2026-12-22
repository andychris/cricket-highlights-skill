"""One command for everything after the stills are approved: sharpen, render all four, check, save, a WhatsApp copy of the Reel, thumbnails, copy to the phone.
  python finish.py <match_dir> <file name> <folder> [--phone] [--only ig,yt,ig_sharp,yt_sharp]
  No-music video for a song the user adds in the app: --only ig_nomusic (needs "song" in match.json)
Prints a few lines, and one small picture out/check.png with frames of every video. Run it in the background. Safe to run again: it skips finished videos,
never overwrites a saved one, renders one at a time (memory), and copies to the phone only if it is connected."""
import sys,os,subprocess,re,shutil,hashlib,json
import cv2,numpy as np
A=sys.argv[1:];PHONE='--phone' in A;A=[a for a in A if a!='--phone'];ONLY='ig,yt,ig_sharp,yt_sharp'
if '--only' in A:i=A.index('--only');ONLY=A[i+1];del A[i:i+2]
d,name,folder=A[:3];HERE=os.path.dirname(os.path.abspath(__file__));os.makedirs(folder,exist_ok=True);bad=0;saved=[]
LAB=dict(ig='INSTAGRAM',yt='YOUTUBE',ig_sharp='INSTAGRAM_SHARP',yt_sharp='YOUTUBE_SHARP_4K',ig_nomusic='REEL_AND_SHORT_NO_MUSIC');SIZE=dict(ig=(1080,1920),yt=(1920,1080),ig_sharp=(1080,1920),yt_sharp=(3840,2160),ig_nomusic=(1080,1920))
run=lambda *a:subprocess.run([*map(str,a)],capture_output=True,text=True,encoding='utf8',errors='replace')
def check(v,f):
    j=json.loads(run('ffprobe','-v','error','-show_entries','stream=codec_type,width,height,duration','-of','json',f).stdout)['streams'];vs=next(s for s in j if s['codec_type']=='video');au=next((s for s in j if s['codec_type']=='audio'),None);D=float(vs['duration']);P=[]
    if (vs['width'],vs['height'])!=SIZE[v]:P.append(f"size {vs['width']}x{vs['height']}")
    if not au or abs(float(au['duration'])-D)>.3:P.append('sound missing or wrong length')
    e=run('ffmpeg','-hide_banner','-nostats','-i',f,'-vf','scale=320:-2,blackdetect=d=0.3','-af','silencedetect=n=-45dB:d=0.4,ebur128=peak=true','-f','null','-').stderr
    I=float(re.findall(r'I: +(-?[\d.]+) LUFS',e)[-1]);pk=float(re.findall(r'Peak: +(-?[\d.]+)',e)[-1])
    if not -15.5<I<-13:P.append(f'loudness {I}')
    if pk>-.5:P.append(f'peak {pk}')
    P+=[f'black at {t}' for t in re.findall(r'black_start:([\d.]+)',e) if float(t)<D-.6]+[f'silence at {t}' for t in re.findall(r'silence_start: ([\d.]+)',e) if float(t)<D-2 and 'nomusic' not in v] # no-music: freeze frames are quiet until the song is added
    return D,f'{D:.0f} s, {I} LUFS, '+('OK' if not P else 'PROBLEM: '+'; '.join(P)),P
def frames(v,f,D,n=14):
    c=cv2.VideoCapture(f);R=[]
    for i in range(n):c.set(0,1000*(.6+i*(D-2)/(n-1)));ok,m=c.read();R.append(cv2.resize(m,(112,200) if v[0]=='i' else (224,126)) if ok else np.zeros((200,112,3) if v[0]=='i' else (126,224,3),np.uint8))
    x=np.hstack(R) if v[0]=='i' else np.vstack([np.hstack(R[:7]),np.hstack(R[7:])]);return np.pad(x,((0,4),(0,max(0,1568-x.shape[1])),(0,0)))
sheet=[];C=json.load(open(f'{d}/match.json',encoding='utf8'))['clips'];cnt=lambda p:len(os.listdir(p)) if os.path.isdir(p) else 0
for v in ONLY.split(','):
    f=f'{d}/out/{v}.mp4';out=f'{folder}/{name}_{LAB[v]}.mp4'
    if os.path.exists(out):print('already saved, kept:',os.path.basename(out),flush=True);saved.append(out);continue
    if v.endswith('sharp'):
        for k in C:
            if cnt(f'{d}/sr/{k}')!=cnt(f'{d}/fr/{k}'):
                r=run(sys.executable,f'{HERE}/sharpen.py',d,k)
                if r.returncode:print('sharpen failed',k,r.stderr[-300:],flush=True)
    r=run(sys.executable,f'{HERE}/render.py',d,v[:2],*(['--sharp'] if v.endswith('sharp') else []),*(['--nomusic'] if v.endswith('nomusic') else []))
    if r.returncode or not os.path.exists(f):print(v,'RENDER FAILED',(r.stderr or r.stdout)[-400:],flush=True);bad=1;continue
    D,msg,P=check(v,f);print(v,msg,flush=True);sheet.append(frames(v,f,D));cv2.imwrite(f'{d}/out/check.png',np.vstack(sheet))
    if P:bad=1;continue
    shutil.copy2(f,out);saved.append(out)
W_=f'{folder}/{name}_WHATSAPP.mp4';src_=next((f'{folder}/{name}_{LAB[v]}.mp4' for v in('ig_sharp','ig') if os.path.exists(f'{folder}/{name}_{LAB[v]}.mp4')),None)
if src_ and not os.path.exists(W_): # 720p under ~15 MB, so WhatsApp hardly compresses it again
    D_=float(run('ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',src_).stdout);kb=int(min(3500,15e6*8/D_/1000-160))
    r=run('ffmpeg','-v','error','-y','-i',src_,'-vf','scale=720:1280:flags=lanczos','-c:v','libx264','-preset','slow','-b:v',f'{kb}k','-maxrate',f'{int(kb*1.3)}k','-bufsize',f'{kb*2}k','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',W_)
    print('whatsapp',f'{os.path.getsize(W_)/1e6:.1f} MB' if r.returncode==0 else 'FAILED '+r.stderr[-200:],flush=True)
    if r.returncode==0:saved.append(W_)
    else:bad=1
for s,l in(('thumb_yt.jpg','YOUTUBE_THUMBNAIL'),('cover_ig.jpg','INSTAGRAM_COVER')): # made by thumb.py
    o=f'{folder}/{name}_{l}.jpg'
    if os.path.exists(f'{d}/out/{s}') and not os.path.exists(o):shutil.copy2(f'{d}/out/{s}',o);saved.append(o);print('saved',os.path.basename(o),flush=True)
K_=f'{folder}/_edit/{name}';os.makedirs(f'{K_}/src',exist_ok=True) # slim copy of the edit (clips, sound, settings) for season reels; frames are made again from it
for f in ['match.json','timeline.py']+[f'src/{k}.{e}' for k in C for e in('mp4','wav')]:
    if os.path.exists(f'{d}/{f}') and (f=='match.json' or not os.path.exists(f'{K_}/{f}')):shutil.copy2(f'{d}/{f}',f'{K_}/{f}')
if PHONE:
    dv=[l.split()[0] for l in run('adb','devices').stdout.splitlines()[1:] if l.endswith('device')]
    if len(dv)!=1:print('phone not copied:',len(dv),'devices connected; run again later')
    else:
        for f in saved:
            t='/sdcard/Movies/Cricket/'+os.path.basename(f);h=hashlib.md5(open(f,'rb').read()).hexdigest();same=lambda:run('adb','-s',dv[0],'shell',f'md5sum "{t}"').stdout[:32]==h
            if not same():run('adb','-s',dv[0],'push',f,t);run('adb','-s',dv[0],'shell',f'am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d "file://{t}"')
            ok=same();bad|=not ok;print('phone','ok' if ok else 'COPY FAILED',os.path.basename(f),flush=True)
print('DONE' if not bad else 'DONE WITH PROBLEMS',f'- look at {d}/out/check.png' if sheet else '');sys.exit(bad)
