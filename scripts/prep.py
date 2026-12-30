"""Find and fetch match footage. Needs yt-dlp, node, ffmpeg.
  python prep.py locate <url|file> <from_s> <to_s> <step_s> <out.png>   time-stamped contact sheet(s), no download
  python prep.py low    <url> <low.mp4>                                 whole match at 360p (about 0.5 GB), makes the next two quick
  python prep.py bars   <low.mp4> <from_s> <to_s> <out.png>             every score-bar change with its time
  python prep.py strips <low.mp4> <out.png> name:second ...             half-second frames before each score change, to find the shot
  python prep.py grab   <match_dir>      1080p clips + audio for every clip in match.json -> src/
  python prep.py sheet  <match_dir> <clip> <from_s> <to_s> <fps>        fine frame sheet of a grabbed clip
  python prep.py shots  <match_dir>      one picture: per ball the 4 likeliest bat-on-ball moments (by sound) -> src/shots.png
  python prep.py hits   <match_dir> b01=18.02,1080,230 ...   note the right moment and the batter's waist (x,y); add ,ux,uy for the umpire of a six
  python prep.py frames <match_dir>      frames for the renderer -> fr/
"""
import sys,json,subprocess,os,glob,shutil,tempfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont
FF=['ffmpeg','-v','error','-y'];run=lambda *a:subprocess.run([*map(str,a)],check=True)
def urls(u,f):
    if os.path.exists(u):return [u]
    return subprocess.run(['yt-dlp','--js-runtimes','node','-q','--no-warnings','-f',f,'-g',u],check=True,capture_output=True,text=True).stdout.split()
def tile(items,out,cols,per=30):
    F=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',26);made=[]
    for p in range(0,len(items),per):
        part=[(l,Image.open(f).convert('RGB')) for l,f in items[p:p+per]];w,h=part[0][1].size
        S=Image.new('RGB',(w*cols,h*-(-len(part)//cols)))
        for i,(l,im) in enumerate(part):
            x,y=w*(i%cols),h*(i//cols);S.paste(im,(x,y));d=ImageDraw.Draw(S);d.rectangle((x,y,x+16*len(l)+8,y+32),fill='black');d.text((x+4,y+2),l,font=F,fill='yellow')
        n=out if p==0 else out.replace('.png',f'_{p//per+1}.png');S.save(n);made.append(n)
    print('\n'.join(made))
def badges(d): # round team badges from the stream's score bar -> badges/<clip>.png: left = batting side, right = bowling side (for a wicket)
    C=json.load(open(f'{d}/match.json',encoding='utf8'));K={q['clip']:q.get('kind') for q in C.get('balls',[])};os.makedirs(f'{d}/badges',exist_ok=True);n=0
    for k,v in C['clips'].items():
        o=f'{d}/badges/{k}.png'
        if os.path.exists(o):n+=1;continue
        for s in(.5,.3,.7,.95): # a moment when the bar is there (white name box)
            f=f'{d}/badges/_bar.png';subprocess.run([*FF,'-ss',str(s if s==.5 else v.get('length',27)*s),'-i',f'{d}/src/{k}.mp4','-frames:v','1','-vf','crop=1920:144:0:936',f])
            if not os.path.exists(f):continue
            im=Image.open(f).convert('RGB');os.remove(f);w=im.crop((150,10,500,100)).convert('L').resize((35,9))
            if im.size!=(1920,144) or sum(p>215 for p in w.tobytes())<150:continue
            x=1790 if K.get(k,'wicket')=='wicket' else 0;b=im.crop((x,0,x+130,130)).resize((520,520),Image.LANCZOS);m=Image.new('L',(520,520),0);ImageDraw.Draw(m).ellipse((8,4,508,504),fill=255);b.putalpha(m);b.save(o);n+=1;break
    print('team badges',n,'of',len(C['clips']))
def main():
    c=sys.argv[1]
    if c=='locate':
        u,a,b,st,out=sys.argv[2:7];U=urls(u,'136/bestvideo[height<=720]')[0];t=tempfile.mkdtemp();L=[];x=float(a)
        while x<=float(b):
            f=f'{t}/{len(L):04d}.png';run(*FF,'-ss',x,'-i',U,'-frames:v',1,'-vf','scale=480:-1',f)
            if os.path.exists(f):L.append((f'{x:g}',f))
            x+=float(st)
        tile(L,out,5);shutil.rmtree(t);return
    if c=='low':
        run('yt-dlp','--js-runtimes','node','-q','--no-warnings','-c','-N',8,'-f','134','-o',sys.argv[3],sys.argv[2]);return
    if c=='bars':
        import cv2,numpy as np
        v,a,b,out=sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5];t=tempfile.mkdtemp();n=max(2,(b-a)//4+1)
        with ThreadPoolExecutor(4) as P:list(P.map(lambda k:run(*FF,'-ss',a+k*n,'-i',v,'-t',min(n,b-a-k*n),'-an','-vf','fps=0.5,crop=640:46:0:312',f'{t}/{k}_%05d.png'),range(4)))
        L=[(a+k*n+2*i,cv2.imread(f)) for k in range(4) for i,f in enumerate(sorted(glob.glob(f'{t}/{k}_*.png')))];shutil.rmtree(t)
        g=lambda m:cv2.cvtColor(m[2:19,205:400],cv2.COLOR_BGR2GRAY).astype(int);p=None;R=[]
        for (s,m),(_,m2) in zip(L,L[1:]):
            x=g(m)
            if np.abs(x-g(m2)).mean()>4 or (p is not None and np.abs(x-p).mean()<=4):continue # still animating, or unchanged
            p=x;q=cv2.resize(m[2:40,45:600],None,fx=1.3,fy=1.3);lab=np.zeros((q.shape[0],80,3),np.uint8);cv2.putText(lab,str(s),(2,32),0,.7,(0,255,255),2);R.append(np.hstack([lab,q]))
        for j in range(0,len(R),93):
            Q=R[j:j+93];Q+=[Q[0]*0]*(-len(Q)%3);h=len(Q)//3;o=out if j==0 else out.replace('.png',f'_{j//93+1}.png');cv2.imwrite(o,np.hstack([np.vstack(Q[k*h:(k+1)*h]) for k in range(3)]));print(o)
        return
    if c=='strips':
        import cv2,numpy as np
        v,out=sys.argv[2:4]
        def one(b):
            n,s=b.split(':');s=float(s)-27;t=tempfile.mkdtemp();run(*FF,'-ss',s,'-i',v,'-t',28,'-an','-vf','fps=2,crop=640:312:0:0,scale=216:-2',f'{t}/%03d.png');R=[]
            for i,f in enumerate(sorted(glob.glob(t+'/*.png'))[:56]):
                m=cv2.imread(f);cv2.putText(m,('' if i%14 else n+': ')+f'{s+i/2:.1f}',(3,12),0,.42,(0,255,255),1);R.append(m)
            shutil.rmtree(t);R+=[R[0]*0]*(56-len(R));x=np.vstack([np.hstack(R[k:k+14]) for k in range(0,56,14)]);return np.vstack([x,np.full((6,x.shape[1],3),255,np.uint8)])
        with ThreadPoolExecutor(6) as P:X=list(P.map(one,sys.argv[4:]))
        for i in range(0,len(X),5):o=out if i==0 else out.replace('.png',f'_{i//5+1}.png');cv2.imwrite(o,np.vstack(X[i:i+5]));print(o)
        return
    d=sys.argv[2];C=json.load(open(f'{d}/match.json',encoding='utf8'))
    if c=='grab':
        os.makedirs(f'{d}/src',exist_ok=True);U=urls(C['url'],'137+140/bestvideo[height<=1080]+bestaudio')
        def one(kv):
            k,v=kv;A=sum((['-ss',v['video_at'],'-t',v['length'],'-i',u] for u in U),[])
            run(*FF,*A,'-map','0:v:0','-map',f'{len(U)-1}:a:0','-vf','scale=1920:1080','-r',30,'-c:v','libx264','-crf',14,'-preset','veryfast','-c:a','aac','-b:a','192k',f'{d}/src/{k}.mp4')
            run(*FF,'-i',f'{d}/src/{k}.mp4','-ac',2,'-ar',48000,'-c:a','pcm_s16le',f'{d}/src/{k}.wav');print('got',k,flush=True)
        with ThreadPoolExecutor(4) as P:list(P.map(one,[(k,v) for k,v in C['clips'].items() if not os.path.exists(f'{d}/src/{k}.wav')])) # reruns fetch only what is missing
    elif c=='hits':
        for a in sys.argv[3:]:
            k,n=a.split('=');n=[float(z) for z in n.split(',')];q=next(q for q in C['balls'] if q['clip']==k);q.update(hit=n[0],x=n[1],y=n[2])
            if len(n)>3:q['umpire']=n[3:5]
        json.dump(C,open(f'{d}/match.json','w',encoding='utf8'),indent=1,ensure_ascii=False);print('still to do:',[q['clip'] for q in C['balls'] if 'hit' not in q])
    elif c=='shots': # sharp sound (heard 0.17 s after it is seen) x movement just before it x usual delay of the bar. Right one among the 4 for 34 of 37 known shots
        import cv2,numpy as np,wave
        R=[]
        for q in C['balls']:
            k=q['clip'];w=wave.open(f'{d}/src/{k}.wav');x=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,2).mean(1);h=240;n=len(x)//h-4
            S=np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x,960)[::h][:n]*np.hanning(960)))[:,16:60];e=np.log1p(S.mean(1));z=np.maximum(0,e[2:]-e[:-2])*np.maximum(0,(e-np.convolve(e,np.ones(60)/60,'same'))[1:-1]);t=np.arange(len(z))/200-.16;T=[]
            r=subprocess.run(['ffmpeg','-v','error','-i',f'{d}/src/{k}.mp4','-vf','fps=10,crop=1000:700:600:40,scale=100:70,format=gray','-f','rawvideo','-'],capture_output=True).stdout
            g=(np.abs(np.diff(np.frombuffer(r,np.uint8).reshape(-1,70,100).astype(int),axis=0))[:,:45]>12).mean((1,2));g=np.convolve(g,np.ones(15)/15)[:len(g)]
            z=np.log(z+.02)+np.log(np.interp(t+.3,np.arange(len(g))/10+.1,g)+.002)-((t-(23 if q.get('kind')=='wicket' else 18))/(10 if q.get('kind')=='wicket' else 8))**2/2;z[t<.5]=-99 # a wicket reaches the bar later
            for _ in range(4):i=z.argmax();T.append(t[i]);z[abs(t-t[i])<.6]=-99
            v=cv2.VideoCapture(f'{d}/src/{k}.mp4');row=[]
            for u in T:
                v.set(1,max(0,round(u*30)));ok,m=v.read();m=m[60:660,700:1500] if ok else np.zeros((600,800,3),np.uint8);m=cv2.resize(m,(400,300))
                for a in range(0,800,100):cv2.line(m,(a//2,0),(a//2,5 if a%200 else 12),(0,255,255),1);a%200 or cv2.putText(m,str(700+a),(a//2+2,22),0,.36,(0,255,255),1)
                for a in range(40,600,100):cv2.line(m,(0,a//2),(8,a//2),(0,255,255),1);cv2.putText(m,str(60+a),(10,a//2+4),0,.36,(0,255,255),1)
                cv2.putText(m,f'{k} {u:.2f}',(270,292),0,.55,(0,255,255),2);row.append(m)
            R.append(np.hstack(row))
        for i in range(0,len(R),6):o=f"{d}/src/shots{'' if i==0 else i//6+1}.png";cv2.imwrite(o,np.vstack(R[i:i+6]));print(o)
    elif c=='sheet':
        k,a,b,fps=sys.argv[3],*map(float,sys.argv[4:7]);t=tempfile.mkdtemp()
        run(*FF,'-ss',a,'-i',f'{d}/src/{k}.mp4','-t',b-a,'-vf',f'fps={fps},scale=480:-1',f'{t}/%04d.png')
        tile([(f'{a+i/fps:.2f}',f) for i,f in enumerate(sorted(glob.glob(t+'/*.png')))],f'{d}/src/{k}_sheet.png',5);shutil.rmtree(t)
    elif c=='frames':
        badges(sys.argv[2])
        for q in C.get('balls',[]): # cut each clip to what the automatic edit needs
            v=C['clips'][q['clip']];v['start']=round(max(0,q['hit']-5),2);v['dur']=round(q['hit']-v['start']+(8 if q.get('umpire') or q.get('kind')=='wicket' else 4.6),2) # wickets: room for the celebration
        if C.get('balls'):json.dump(C,open(f'{d}/match.json','w',encoding='utf8'),indent=1,ensure_ascii=False)
        def one(kv):
            k,v=kv;o=f'{d}/fr/{k}';shutil.rmtree(o,ignore_errors=True);os.makedirs(o)
            run(*FF,'-ss',v['start'],'-i',f'{d}/src/{k}.mp4','-t',v['dur'],'-vf',f"crop=1920:{C.get('crop_h',936)}:0:0",'-q:v',1,'-qmin',1,'-start_number',0,f'{o}/%05d.jpg');print(k,len(os.listdir(o)),'frames')
        with ThreadPoolExecutor(4) as P:list(P.map(one,C['clips'].items()))
main()
