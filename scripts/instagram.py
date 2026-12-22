"""Instagram Reels (optional): Instagram API with Unified login, for a professional (Creator or Business) account.
  python instagram.py check                                   which account the saved login belongs to, posts left today; posts nothing
  python instagram.py <folder> <Name> --post [--standard]     PUBLISHES the Reel (public at once) with the caption from <Name>_DESCRIPTIONS.txt
Only with the user's clear yes for that Reel. Sharpened file unless --standard. Keeps <Name>_instagram.json so nothing is posted twice.
Setup in README.md; the login is kept in ~/.cricket-highlights/credentials.json, saved by ig_token.py from the clipboard.
The video goes up directly (resumable upload to rupload.facebook.com), so no public web address is needed."""
import sys,os,re,json,time,urllib.request,urllib.parse
CRED=os.path.expanduser('~/.cricket-highlights/credentials.json');G='https://graph.instagram.com/v23.0'
def call(method,url,data=None,headers=None,body=None):
    if data:body=urllib.parse.urlencode(data).encode()
    r=urllib.request.Request(url,data=body,method=method,headers=headers or {})
    try:return json.loads(urllib.request.urlopen(r,timeout=600).read() or b'{}')
    except urllib.error.HTTPError as e:sys.exit(f'Instagram said {e.code}: {e.read().decode(errors="replace")[:400]}')
C=json.load(open(CRED,encoding='utf8'));I=C.get('instagram') or {}
if not I.get('access_token'):sys.exit('no Instagram login yet: see Instagram in README.md')
tok=I['access_token']
if not tok.startswith('IG'):G='https://graph.facebook.com/v23.0' # a Facebook-login token (Unified login) talks to Facebook's API
if tok.startswith('IG') and time.time()-I.get('refreshed',0)>86400: # long-lived tokens are renewed for 60 more days once they are a day old
    r=call('GET',f"https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token&access_token={tok}")
    if r.get('access_token'):tok=I['access_token']=r['access_token'];I['refreshed']=time.time();json.dump(C,open(CRED,'w',encoding='utf8'),indent=2)
me=call('GET',f"{G}/me?fields={'user_id,username,account_type' if tok.startswith('IG') else 'id,name'}&access_token={tok}");uid=I.get('user_id') or me.get('user_id')
if not uid:sys.exit('add "user_id" (the Instagram account id from the app dashboard) to the instagram login in credentials.json')
if sys.argv[1]=='check':
    lim=call('GET',f"{G}/{uid}/content_publishing_limit?fields=quota_usage,config&access_token={tok}")
    acc=call('GET',f"{G}/{uid}?fields=username&access_token={tok}");print('account:',acc.get('username'),'| posts used in 24 h:',lim.get('data',[{}])[0]);sys.exit()
folder,name=sys.argv[1:3];std='--standard' in sys.argv
if '--post' not in sys.argv:sys.exit('add --post to publish (it goes public at once; only with the user\'s yes)')
T=dict(re.findall(r'===== (.+?) =====\n(.*?)(?=\n+=====|\Z)',open(f'{folder}/{name}_DESCRIPTIONS.txt',encoding='utf8').read(),re.S))
cap=T['INSTAGRAM REEL: CAPTION'].strip();f=f"{folder}/{name}_{'INSTAGRAM' if std else 'INSTAGRAM_SHARP'}.mp4"
if not os.path.exists(f):f=f'{folder}/{name}_INSTAGRAM.mp4'
if len(cap)>2200 or cap.count('#')>30:sys.exit('caption over 2200 characters or 30 hashtags')
log=f'{folder}/{name}_instagram.json';L=json.load(open(log)) if os.path.exists(log) else {}
if L.get('id'):sys.exit(f"already posted: {L.get('permalink')}")
c=call('POST',f'{G}/{uid}/media',dict(media_type='REELS',upload_type='resumable',caption=cap,share_to_feed='true',access_token=tok))
n=os.path.getsize(f);up=call('POST',c['uri'],headers={'Authorization':f'OAuth {tok}','offset':'0','file_size':str(n)},body=open(f,'rb').read())
if not up.get('success'):sys.exit(f'upload refused: {up}')
for _ in range(120): # Instagram processes the video; usually under two minutes
    s=call('GET',f"{G}/{c['id']}?fields=status_code,status&access_token={tok}")
    if s.get('status_code')=='FINISHED':break
    if s.get('status_code')=='ERROR':sys.exit(f"Instagram could not process it: {s.get('status')}")
    time.sleep(5)
else:sys.exit('still processing after 10 minutes: run again later')
p=call('POST',f'{G}/{uid}/media_publish',dict(creation_id=c['id'],access_token=tok))
link=call('GET',f"{G}/{p['id']}?fields=permalink&access_token={tok}").get('permalink')
json.dump(dict(id=p['id'],permalink=link,file=os.path.basename(f),at=time.strftime('%Y-%m-%d %H:%M')),open(log,'w'));print('posted to',uid,link)
