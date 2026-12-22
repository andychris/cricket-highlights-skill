# Optional AI sharpening: python sharpen.py <match_dir> [clip]  (no clip = every clip in match.json; fr/ -> sr/, frames are 2x size). Needs torch+CUDA.
# Models: realesr-general-x4v3.pth + realesr-general-wdn-x4v3.pth from the official xinntao/Real-ESRGAN v0.2.5.0 release, in ~/.cache/realesrgan
import torch,torch.nn as nn,cv2,numpy as np,sys,os,glob,ctypes,time,json,shutil
from concurrent.futures import ThreadPoolExecutor
ctypes.windll.kernel32.SetThreadExecutionState(0x80000001) # keep awake only while this runs
class Net(nn.Module):
    def __init__(s,nf=64,nc=32,up=4):
        super().__init__();b=[nn.Conv2d(3,nf,3,1,1),nn.PReLU(nf)]
        for _ in range(nc):b+=[nn.Conv2d(nf,nf,3,1,1),nn.PReLU(nf)]
        b.append(nn.Conv2d(nf,3*up*up,3,1,1));s.body=nn.ModuleList(b);s.up=nn.PixelShuffle(up)
    def forward(s,x):
        o=x
        for l in s.body:o=l(o)
        return s.up(o)+nn.functional.interpolate(x,scale_factor=4,mode='nearest')
A,B=[torch.load(f'{os.path.expanduser("~")}/.cache/realesrgan/{n}.pth',map_location='cpu',weights_only=True)['params'] for n in('realesr-general-x4v3','realesr-general-wdn-x4v3')]
dn=.5;n=Net();n.load_state_dict({k:A[k]*dn+B[k]*(1-dn) for k in A});n=n.cuda().half().eval().to(memory_format=torch.channels_last);torch.backends.cudnn.benchmark=True
def up2(img):
    x=torch.from_numpy(img[...,::-1].copy()).cuda().half().permute(2,0,1)[None]/255;out=[]
    with torch.no_grad():
        for y in range(0,x.shape[2],312): # strips with overlap to fit in memory
            a=max(0,y-16);b=min(x.shape[2],y+328);o=n(x[:,:,a:b]).clamp(0,1);o=nn.functional.avg_pool2d(o,2);out.append(o[:,:,(y-a)*2:(min(y+312,x.shape[2])-a)*2])
        o=torch.cat(out,2)
    return (o[0].permute(1,2,0).float().cpu().numpy()[...,::-1]*255).round().astype(np.uint8)
if __name__=='__main__':
    d=sys.argv[1];C=sys.argv[2:3] or list(json.load(open(f'{d}/match.json',encoding='utf8'))['clips'])
    for c in C:
        o_=f'{d}/sr/{c}';shutil.rmtree(o_,ignore_errors=True);os.makedirs(o_);F=sorted(glob.glob(f'{d}/fr/{c}/*.jpg'));t=time.time()
        if not F:sys.exit(f'no frames in fr/{c}: run prep.py frames first')
        def save(f,a,o):
            base=cv2.resize(a,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
            if not cv2.imwrite(f'{o_}/{os.path.basename(f)}',cv2.addWeighted(o,.75,base,.25,0),[1,96]):raise OSError('could not write '+f)
        with ThreadPoolExecutor(6) as P: # about 2.5-3 frames/s; the GPU is the limit
            J=[]
            for f in F:
                a=cv2.imread(f);J.append(P.submit(save,f,a,up2(a)))
                if len(J)>12:J.pop(0).result()
            for j in J:j.result()
        print(c,len(F),'done',round(time.time()-t),'s',flush=True)
