# python get_music.py: download the tracks in music/tracks.json and the crowd sounds in sfx/sounds.json that are missing (Mixkit, free licence)
import json,os,urllib.request
base=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
for folder,lst,key in (('music','tracks.json','tracks'),('sfx','sounds.json','sounds')):
    d=os.path.join(base,folder)
    for n,t in json.load(open(f'{d}/{lst}',encoding='utf8'))[key].items():
        if os.path.exists(f'{d}/{n}'):print('have',n);continue
        r=urllib.request.Request(t['url'],headers={'User-Agent':'Mozilla/5.0'});open(f'{d}/{n}','wb').write(urllib.request.urlopen(r).read());print('got',n)
