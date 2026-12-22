"""Save the Instagram token from the clipboard into ~/.cricket-highlights/credentials.json without printing it.
  python ig_token.py <instagram_user_id>      (copy the token in the Meta app dashboard first: Generate token > Copy)"""
import sys,os,json,subprocess
t=subprocess.run(['powershell','-NoProfile','-c','Get-Clipboard'],capture_output=True,text=True).stdout.strip()
if len(t)<50 or ' ' in t:sys.exit('the clipboard does not hold a token: click Copy next to the token and run this again')
p=os.path.expanduser('~/.cricket-highlights/credentials.json');C=json.load(open(p,encoding='utf8')) if os.path.exists(p) else {}
C['instagram']=dict(access_token=t,user_id=sys.argv[1]);os.makedirs(os.path.dirname(p),exist_ok=True)
json.dump(C,open(p,'w',encoding='utf8'),indent=2)
subprocess.run(['powershell','-NoProfile','-c','Set-Clipboard -Value " "'])
print(f'saved the Instagram token ({len(t)} characters, starts {t[:2]}) and cleared the clipboard')
