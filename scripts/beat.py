# python beat.py <mp3> ...: tempo, first beat and energy per second, to fill music/tracks.json. If a half-speed tempo wins (70 for 140), double it.
import numpy as np,subprocess,sys
SR=22050
for f in sys.argv[1:]:
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,np.float32)
    H=256;n=(len(x)-1024)//H;S=np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x,1024)[::H][:n]*np.hanning(1024)));L=np.log1p(20*S)
    o=np.maximum(0,np.diff(L,axis=0)).sum(1);o=np.maximum(0,o-np.convolve(o,np.ones(40)/40,'same'));fr=SR/H;t=np.arange(len(o))/fr
    B=np.arange(70,180,.05);P=np.array([abs((o*np.exp(-2j*np.pi*t*b/60)).sum()) for b in B])
    top=[];Q=P.copy()
    for _ in range(4):
        i=Q.argmax();top.append((round(float(B[i]),2),round(float(P[i]/P.max()),2)));Q[abs(B-B[i])<2]=0
    b=top[0][0];ph=(-np.angle((o*np.exp(-2j*np.pi*t*b/60)).sum())/(2*np.pi)*60/b)%(60/b)
    e=np.sqrt([np.mean(x[i*SR:(i+1)*SR]**2) for i in range(len(x)//SR)]);print(f,'len',round(len(x)/SR,1),'bpm',top,'first beat',round(ph,3));print('  energy/s:',' '.join(str(int(99*v/e.max())) for v in e))
