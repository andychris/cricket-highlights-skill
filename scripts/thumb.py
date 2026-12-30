"""YouTube thumbnail (1280x720) and Instagram Reel cover (1080x1920) from one moment of the match, in the video's style.
  python thumb.py <match_dir> <clip> <second> <x> <y> [width]
<clip> <second>: a frame in fr/ (clip seconds, as in timeline.py), best a celebration or appeal facing the camera.
<x> <y>: the player in the 1920x936 source picture; [width]: source pixels across the thumbnail (default 1000, smaller = closer).
Uses the sharpened frame from sr/ when there is one. Text from match.json: player, figures, figures_line, teams or role, event.
Writes out/thumb_yt.jpg (under 2 MB, as YouTube wants) and out/cover_ig.jpg."""
import sys,os,json,cv2,numpy as np
import palettes
from PIL import Image,ImageDraw,ImageFont
d,clip,sec,x,y=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]);WID=float(sys.argv[6]) if len(sys.argv)>6 else 1000
C=json.load(open(f'{d}/match.json',encoding='utf8'));T,A,N=[tuple(C['colors'][k]) for k in('team','accent','dark')];WH=(255,255,255)
p=palettes.palette(C) or (palettes.P['lime'] if palettes.style(C)=='neon' else None) # the colours of the video's look
if p:A,T,N=p[0],p[1],p[4]
i=int(round((sec-C['clips'][clip]['start'])*30));k=2 if os.path.exists(f'{d}/sr/{clip}/{i:05d}.jpg') else 1
img=cv2.imread(f"{d}/{'sr' if k==2 else 'fr'}/{clip}/{i:05d}.jpg")
if img is None:sys.exit(f'no frame {i} in fr/{clip}: second {sec} is outside the clip')
img=cv2.cvtColor(img,cv2.COLOR_BGR2RGB)
def crop(W,H,w,dy=0): # dy: source pixels to move the picture up (the player sits higher)
    w=min(w,930*W/H);h=w*H/W;cx=min(max(x,w/2),1920-w/2);cy=min(max(y+dy,h/2),934-h/2)
    a=img[int((cy-h/2)*k):int((cy+h/2)*k),int((cx-w/2)*k):int((cx+w/2)*k)];o=cv2.resize(a,(W,H),interpolation=cv2.INTER_CUBIC if a.shape[1]<W else cv2.INTER_AREA)
    o=cv2.addWeighted(o,1.4,cv2.GaussianBlur(o,(0,0),2),-.4,0).astype(np.float32);g=o.mean(2,keepdims=True);return np.clip(g+(o-g)*1.25,0,255)
def font(sz,wd=75):
    f=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',sz);f.set_variation_by_axes([700,wd]);return f
def put(f,s,sz,col,x0,y0,anchor='l',maxw=None,sk=.18):
    while maxw and font(sz).getbbox(s)[2]>maxw and sz>20:sz-=2
    fo=font(sz);b=fo.getbbox(s);p=int(sz*.3);w,h=b[2]-b[0]+2*p,b[3]-b[1]+2*p
    im=Image.new('L',(w,h),0);ImageDraw.Draw(im).text((p-b[0],p-b[1]),s,font=fo,fill=255);m=np.array(im);e=int(h*sk)
    m=cv2.warpAffine(m,np.float32([[1,-sk,e],[0,1,0]]),(w+e,h)).astype(np.float32)/255;dd=max(2,sz//20)
    sh=cv2.GaussianBlur(np.roll(m,(dd,dd),(0,1)),(0,0),max(1.,sz/24))*.8
    X=int(x0-(m.shape[1]/2 if anchor=='c' else 0));Y=int(y0)
    for a,c in((sh,(0,0,0)),(m,col)):
        H_,W_=f.shape[:2];xa,ya,xb,yb=max(X,0),max(Y,0),min(X+a.shape[1],W_),min(Y+a.shape[0],H_)
        q=a[ya-Y:yb-Y,xa-X:xb-X,None];f[ya:yb,xa:xb]=f[ya:yb,xa:xb]*(1-q)+np.array(c,np.float32)*q
    return Y+h
def bar(f,x0,y0,w,h,col,sk=.18):
    m=np.zeros(f.shape[:2],np.uint8);e=h*sk;cv2.fillPoly(m,[np.int32([[x0+e,y0],[x0+w+e,y0],[x0+w,y0+h],[x0,y0+h]])],255,cv2.LINE_AA)
    q=(m/255.)[...,None];f[:]=f*(1-q)+np.array(col,np.float32)*q
fig=C.get('figures','');who=C.get('player','');line=C.get('figures_line','');tag=C.get('teams') or C.get('role','');ev=C.get('event','')
# YouTube: picture on the right, dark slant on the left with the figures
W,H=1280,720;f=crop(W,H,WID);xx=np.arange(W)[None,:,None]/W;f=f*(1-.88*np.clip((.62-xx)/.25,0,1))+np.array(N,np.float32)*.88*np.clip((.62-xx)/.25,0,1)
bar(f,-20,40,560,58,T);put(f,tag,34,WH,18,46,maxw=520)
yb=put(f,fig,250 if len(fig)<=4 else 190,A,30,95,maxw=620);yb=put(f,who,86,WH,36,yb-30,maxw=600);put(f,line,34,(205,215,240),40,yb-10,maxw=580)
bar(f,-20,H-14,W+40,14,A)
q=[95,85,75,65];out=f'{d}/out/thumb_yt.jpg';os.makedirs(f'{d}/out',exist_ok=True)
for v in q:
    cv2.imwrite(out,cv2.cvtColor(f.astype(np.uint8),cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,v])
    if os.path.getsize(out)<2e6:break
# Instagram cover: full picture, figures in the lower half (the grid shows the middle 3:4, so keep text inside it)
W,H=1080,1920;f=crop(W,H,min(WID*.5,460),200);yy=np.arange(H)[:,None,None]/H;g=np.clip((yy-.55)/.12,0,1)*.88;f=f*(1-g)+np.array(N,np.float32)*g
bar(f,60,1150,720,56,T);put(f,tag,34,WH,80,1155,maxw=680)
yb=put(f,fig,220 if len(fig)<=4 else 170,A,540,1185,'c',maxw=960);yb=put(f,who,84,WH,540,yb-40,'c',maxw=960);yb=put(f,line if not ev else ev,38,(205,215,240),540,yb-10,'c',maxw=960)
if yb>1680:print('warning: cover text runs below the 3:4 grid view')
cv2.imwrite(f'{d}/out/cover_ig.jpg',cv2.cvtColor(f.astype(np.uint8),cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,92])
print('wrote',out,round(os.path.getsize(out)/1e6,2),'MB and',f'{d}/out/cover_ig.jpg','from',('sr' if k==2 else 'fr'),f'{clip} frame {i}')
