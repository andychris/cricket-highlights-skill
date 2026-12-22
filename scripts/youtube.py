"""Optional: upload to YouTube with the titles and descriptions from <Name>_DESCRIPTIONS.txt.
  python youtube.py signin                                       opens Google's sign-in page; the user signs in and picks their channel
  python youtube.py <folder> <Name> video|short [--standard]     always uploads as PRIVATE; the user decides when it goes public (YouTube Studio)
Needs your own Google OAuth client (Desktop app, YouTube Data API v3 enabled) saved as ~/.cricket-highlights/client_secret.json,
and pip install google-api-python-client google-auth-oauthlib. The login is kept in ~/.cricket-highlights/youtube_token.json.
If profile.json has "youtube_channel_id", uploads to any other channel are reported as wrong. Sharpened file unless --standard.
Keeps <Name>_youtube.json so that nothing is uploaded twice."""
import sys,os,re,json
HOME=os.path.join(os.path.expanduser('~'),'.cricket-highlights');SECRET=f'{HOME}/client_secret.json';TOKEN=f'{HOME}/youtube_token.json'
SCOPES=['https://www.googleapis.com/auth/youtube.upload']
PROF=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','profile.json')
CHANNEL=json.load(open(PROF,encoding='utf8')).get('youtube_channel_id') if os.path.exists(PROF) else None
if not os.path.exists(SECRET):sys.exit(f'no {SECRET}: see the YouTube section of README.md, or upload by hand in YouTube Studio')
if sys.argv[1]=='signin':
    from google_auth_oauthlib.flow import InstalledAppFlow
    c=InstalledAppFlow.from_client_secrets_file(SECRET,SCOPES).run_local_server(port=0,timeout_seconds=1500,prompt='select_account consent')
    open(TOKEN,'w',encoding='utf8').write(c.to_json());print('signed in');sys.exit()
folder,name,kind=sys.argv[1:4];std='--standard' in sys.argv
T=dict(re.findall(r'===== (.+?) =====\n(.*?)(?=\n+=====|\Z)',open(f'{folder}/{name}_DESCRIPTIONS.txt',encoding='utf8').read(),re.S))
K=dict(video='YOUTUBE VIDEO',short='YOUTUBE SHORT')[kind];title,text=T[K+': TITLE'].strip(),T[K+': DESCRIPTION'].strip()
if len(title)>100 or len(text.encode())>5000 or re.search('[<>]',title+text):sys.exit('title over 100 characters, description over 5000, or < > in the text')
f=f"{folder}/{name}_"+dict(video='YOUTUBE' if std else 'YOUTUBE_SHARP_4K',short='INSTAGRAM' if std else 'INSTAGRAM_SHARP')[kind]+'.mp4'
log=f'{folder}/{name}_youtube.json';L=json.load(open(log)) if os.path.exists(log) else {}
if kind in L:sys.exit(f'already uploaded: https://youtu.be/{L[kind]}')
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
if not os.path.exists(TOKEN):sys.exit('not signed in: run youtube.py signin')
c=Credentials.from_authorized_user_file(TOKEN,SCOPES)
try:c.refresh(Request())
except Exception as e:sys.exit('the saved YouTube login has expired or is missing: run youtube.py signin: '+type(e).__name__)
tags=[t for t in dict.fromkeys(re.findall(r'#(\w+)',title+' '+text)) if t!='shorts']
q=build('youtube','v3',credentials=c).videos().insert(part='snippet,status',body=dict(snippet=dict(title=title,description=text,tags=tags,categoryId='17'),status=dict(privacyStatus='private',selfDeclaredMadeForKids=False)),media_body=MediaFileUpload(f,chunksize=16<<20,resumable=True))
r=None
while r is None:_,r=q.next_chunk(num_retries=8)
L[kind]=r['id'];json.dump(L,open(log,'w'));ok=not CHANNEL or r['snippet']['channelId']==CHANNEL
th=f'{folder}/{name}_YOUTUBE_THUMBNAIL.jpg'
if kind=='video' and ok and os.path.exists(th): # needs a verified channel; a refusal does not stop anything
    try:build('youtube','v3',credentials=c).thumbnails().set(videoId=r['id'],media_body=MediaFileUpload(th,mimetype='image/jpeg')).execute();print('thumbnail set',flush=True)
    except Exception as e:print('thumbnail not set (verify the channel, or add it in YouTube Studio):',str(e)[:150],flush=True)
print(kind,'uploaded as',r['status']['privacyStatus'],'to',r['snippet'].get('channelTitle'),'' if ok else 'WRONG CHANNEL: tell the user',f"https://youtu.be/{r['id']}",os.path.basename(f),flush=True);sys.exit(not ok)
