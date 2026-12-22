# python get_music.py: download the tracks listed in music/tracks.json that are missing (Mixkit, free licence)
import json,os,urllib.request
d=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','music')
for n,t in json.load(open(d+'/tracks.json',encoding='utf8'))['tracks'].items():
    if os.path.exists(f'{d}/{n}'):print('have',n);continue
    r=urllib.request.Request(t['url'],headers={'User-Agent':'Mozilla/5.0'});open(f'{d}/{n}','wb').write(urllib.request.urlopen(r).read());print('got',n)
